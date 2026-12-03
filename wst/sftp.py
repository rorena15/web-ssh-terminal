"""SFTP over WebSocket.

터미널 세션(SSH 연결) 하나에 SFTP 채널을 여러 개 열 수 있다:
탐색용 WebSocket 1개 + 전송 묶음마다 WebSocket 1개 → 큰 파일 전송 중에도 탐색 가능.

요청(JSON):  {id, op, ...}
응답(JSON):  {id, ok: true, ...} 또는 {id, error: "...", code?}
get: {id, ok, size} → 바이너리 조각들 → {id, done}
put: {id, ok} 후 클라이언트가 바이너리 조각들 → {op: put_end} → {id, done}
"""
import asyncio
import errno
import json
import secrets
import shlex
import socket
import stat
import threading
import time

import paramiko
from websockets.exceptions import ConnectionClosed

from wst.term import term_cwd
from wst import common
from wst.sshconn import exec_no_stdin

CHUNK = 256 * 1024
EDIT_LIMIT = 10 * 1024 * 1024
WALK_LIMIT = 100_000


# 파일명이 UTF-8이 아닌 서버(EUC-KR 등)에서도 깨지지 않게, paramiko가 문자열을
# 원래 바이트로 되돌릴 수 있는 형태(surrogateescape)로 디코딩하도록 바꿈.
def _get_text(self):
    return self.get_string().decode("utf-8", "surrogateescape")


paramiko.message.Message.get_text = _get_text


class OpError(Exception):
    def __init__(self, msg, code=None):
        super().__init__(msg)
        self.code = code


def _err(e, client=None):
    if isinstance(e, OpError):
        return str(e)
    if isinstance(e, EOFError):
        return "SSH 연결이 끊겨 전송이 중단되었습니다"
    code = getattr(e, "errno", None)
    msg = {errno.ENOENT: "파일/폴더가 없습니다", errno.EACCES: "권한이 없습니다",
           errno.EEXIST: "이미 존재합니다"}.get(code)
    if msg:
        return msg
    if hasattr(client, "get_transport") and isinstance(e, (paramiko.SSHException, socket.error)):
        t = client.get_transport()
        if not (t and t.is_active()):
            return "SSH 연결이 끊겨 전송이 중단되었습니다"
    s = str(e)
    if "Failure" in s:
        return "실패 (폴더가 비어 있지 않거나 권한 문제일 수 있음)"
    return s or type(e).__name__


# ── 끌어서 내려받기: 브라우저가 파일 행을 탐색기로 끌면 /dl/<표>/<이름> 을 받아 간다 ──
DL_TICKETS = {}                # 표 → (세션, 서버 경로 bytes, 이름, 만료 시각)
DL_TICKETS_LOCK = threading.Lock()
DL_LIMIT = 512 << 20           # 메모리에 올려 보내므로 크기 제한 (큰 파일은 ⬇ 버튼)


def make_ticket(sess, srv_path, name):
    now = time.time()
    tok = secrets.token_urlsafe(18)
    with DL_TICKETS_LOCK:
        for k in [k for k, v in DL_TICKETS.items() if v[3] < now]:
            DL_TICKETS.pop(k, None)
        DL_TICKETS[tok] = (sess, srv_path, name, now + 300)
    return tok


def close_dl(sess):
    with DL_TICKETS_LOCK:
        for tok, ticket in list(DL_TICKETS.items()):
            if ticket[0] is sess:
                DL_TICKETS.pop(tok, None)
    with sess.setdefault("dl_lock", threading.Lock()):
        sess["dl_closed"] = True
        sftp = sess.pop("dl_sftp", None)
        if sftp is not None:
            try:
                sftp.close()
            except Exception:
                pass


def read_ticket(tok):
    """(이름, 내용) 또는 None. 블로킹 → 스레드에서 호출."""
    with DL_TICKETS_LOCK:
        t = DL_TICKETS.pop(tok, None)
    if not t or t[3] < time.time():
        return None
    sess, path, name, _ = t
    with sess.setdefault("dl_lock", threading.Lock()):
        if sess.get("dl_closed"):
            return None
        for attempt in range(2):
            sftp = sess.get("dl_sftp")
            try:
                if sftp is None:
                    sftp = sess["client"].open_sftp()
                    sess["dl_sftp"] = sftp
                if (sftp.stat(path).st_size or 0) > DL_LIMIT:
                    raise OpError(f"{DL_LIMIT >> 20}MB보다 큰 파일은 ⬇ 내려받기 버튼을 쓰세요")
                with sftp.open(path, "rb") as f:
                    f.prefetch()
                    return name, f.read()
            except OpError:
                raise
            except Exception:
                sess.pop("dl_sftp", None)
                if sftp is not None:
                    try:
                        sftp.close()
                    except Exception:
                        pass
                if attempt:
                    raise


async def sftp_handler(ws, sess):
    async def T(fn, *args):
        # 취소돼도 Paramiko 작업은 스레드에서 계속된다. 정리 전에 끝까지 기다린다.
        task = asyncio.create_task(asyncio.to_thread(fn, *args))
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            try:
                await task
            except Exception:
                pass
            raise
    enc = sess["enc"]
    client = sess["client"]

    def to_srv(s):            # 화면 문자열 → 서버 바이트 경로
        return s.encode(enc, "replace")

    def to_disp(s):           # paramiko 문자열(surrogateescape) → 화면 문자열
        return s.encode("utf-8", "surrogateescape").decode(enc, "replace")

    def raw(s):
        return s.encode("utf-8", "surrogateescape")

    def join(a, b):
        return a.rstrip(b"/") + b"/" + b

    async def reply(**obj):
        await ws.send(json.dumps(obj, ensure_ascii=False))

    fallback_error = None
    listed = False
    try:
        sftp = await T(client.open_sftp)
    except Exception as e:
        print(f"[!] SFTP open 실패: {type(e).__name__}: {common.diagnostic_text(e)}")
        if not isinstance(client, paramiko.SSHClient):
            await reply(id=0, error=f"SFTP를 열 수 없습니다: {_err(e, client)}")
            return
        from wst import fsadapt                      # SFTP 서브시스템이 꺼진 서버 → 셸 명령(ls·cat…)으로 대신 (SCP 모드)
        fallback_error = str(e) or type(e).__name__
        sftp = fsadapt.ShellSftp(client)

    def is_dir(a):
        return stat.S_ISDIR(a.st_mode or 0)

    def do_list(path):
        real = sftp.normalize(to_srv(path or "."))
        rb = raw(real)
        out = []
        for a in sftp.listdir_attr(rb):
            mode = a.st_mode or 0
            is_link = stat.S_ISLNK(mode)
            d = stat.S_ISDIR(mode)
            if is_link:
                try:
                    d = stat.S_ISDIR(sftp.stat(join(rb, raw(a.filename))).st_mode)
                except OSError:
                    pass
            ln = (getattr(a, "longname", "") or "").split()
            owner = to_disp(ln[2]) if len(ln) >= 8 else str(a.st_uid)
            group = to_disp(ln[3]) if len(ln) >= 8 else str(a.st_gid)
            out.append({"name": to_disp(a.filename), "dir": d, "link": is_link,
                        "size": a.st_size or 0, "mtime": a.st_mtime or 0,
                        "perm": stat.filemode(mode), "mode": stat.S_IMODE(mode),
                        "owner": owner, "group": group})
        out.sort(key=lambda x: (not x["dir"], x["name"].lower()))
        return to_disp(real), out

    def do_walk(path):
        """폴더 전체 목록 (폴더 다운로드용). 심볼릭 링크 폴더는 따라가지 않음."""
        root = to_srv(path)
        res, stack = [], [(root, "")]
        while stack:
            d, rel = stack.pop()
            for a in sftp.listdir_attr(d):
                name = to_disp(a.filename)
                r = f"{rel}/{name}" if rel else name
                if is_dir(a):
                    res.append({"rel": r, "dir": True})
                    stack.append((join(d, raw(a.filename)), r))
                elif stat.S_ISREG(a.st_mode or 0):
                    res.append({"rel": r, "dir": False, "size": a.st_size or 0})
                if len(res) > WALK_LIMIT:
                    raise OpError(f"파일이 너무 많습니다 ({WALK_LIMIT:,}개 초과)")
        return res

    def do_find(path, pattern, limit=300, depth=8):
        """path 아래에서 이름이 pattern(* ? 사용, 대소문자 무시)에 맞는 항목. 심볼릭 링크 폴더는 따라가지 않음."""
        import fnmatch
        pat = pattern if any(c in pattern for c in "*?[") else f"*{pattern}*"
        res, stack, seen = [], [(to_srv(path), path.rstrip("/") or "/", 0)], 0
        while stack and len(res) < limit:
            d, disp, lv = stack.pop()
            try:
                items = sftp.listdir_attr(d)
            except OSError:
                continue
            for a in items:
                seen += 1
                name = to_disp(a.filename)
                full = (disp.rstrip("/") + "/" + name)
                if fnmatch.fnmatch(name.lower(), pat.lower()):
                    res.append({"path": full, "dir": is_dir(a), "size": a.st_size or 0, "mtime": a.st_mtime or 0})
                    if len(res) >= limit:
                        break
                if is_dir(a) and lv < depth:
                    stack.append((join(d, raw(a.filename)), full, lv + 1))
            if seen > 200000:
                break
        return {"results": res, "truncated": len(res) >= limit or bool(stack)}

    def copy_from(m):
        src_sess = common.SESSIONS.get(m["srcSid"])
        if not src_sess:
            raise OpError("원본 탭의 연결이 끊어졌습니다")
        with common.transfer(src_sess):
            try:
                return do_xcopy(src_sess, m["items"], m["dst"])
            except (paramiko.SSHException, OSError) as e:
                message = _err(e, src_sess["client"])
                if message == "SSH 연결이 끊겨 전송이 중단되었습니다":
                    raise EOFError(str(e)) from e
                raise

    def do_xcopy(src_sess, items, dst_dir):
        """다른 탭(세션)의 파일·폴더를 이 세션의 dst_dir로 복사 (두 칸 탐색기 / 서버 ↔ 서버). 서버 안에서 바로 흘려보냄."""
        senc = src_sess["enc"]
        try:
            src = src_sess["client"].open_sftp()
        except Exception:
            from wst import fsadapt
            src = fsadapt.ShellSftp(src_sess["client"])
        n = size = 0

        def same_server():
            try:
                a, b = src_sess["client"].get_transport(), sess["client"].get_transport()
                return (a.getpeername() == b.getpeername()
                        and a.get_remote_server_key().asbytes() == b.get_remote_server_key().asbytes())
            except Exception:
                return False
        same = same_server()
        to_windows = type(sftp).__name__ == "LocalSftp"

        def bad_name(name):
            bad = (b"/", b"\\", b"\0", b":") if to_windows else (b"/", b"\0")
            return name in (b"", b".", b"..") or any(c in name for c in bad)

        def cp_file(sp, dp):
            nonlocal n, size
            if same and sp == dp:
                raise OpError("같은 파일로 복사할 수 없습니다")
            with src.open(sp, "rb") as fi, sftp.open(dp, "wb") as fo:
                fi.prefetch()
                fo.set_pipelined(True)
                while chunk := fi.read(CHUNK):
                    fo.write(chunk)
                    size += len(chunk)
            n += 1

        def cp_dir(sp, dp):
            try:
                sftp.mkdir(dp)
            except OSError:
                pass
            for a in src.listdir_attr(sp):
                name = a.filename.encode("utf-8", "surrogateescape")
                if stat.S_ISLNK(a.st_mode or 0) or bad_name(name):     # ..\x 같은 이름은 대상 폴더 밖으로 나갈 수 있음
                    continue
                (cp_dir if stat.S_ISDIR(a.st_mode or 0) else cp_file)(join(sp, name), join(dp, name))
        try:
            for it in items:
                sp = it["path"].encode(senc, "replace")
                name = it["path"].rstrip("/").rsplit("/", 1)[-1]
                if bad_name(to_srv(name)):
                    raise OpError(f"이 이름은 복사할 수 없습니다: {name}")
                dp = join(to_srv(dst_dir), to_srv(name))
                if same and it.get("dir") and (dp == sp or dp.startswith(sp.rstrip(b"/") + b"/")):
                    raise OpError("폴더를 자기 자신 안으로 복사할 수 없습니다")
                (cp_dir if it.get("dir") else cp_file)(sp, dp)
        finally:
            src.close()
        return {"count": n, "bytes": size}

    def do_mkdirs(path):
        parts = to_srv(path).split(b"/")
        cur = b"/" if path.startswith("/") else b""
        for p in parts:
            if not p:
                continue
            cur = join(cur, p) if cur not in (b"", b"/") else cur + p
            try:
                if not is_dir(sftp.stat(cur)):
                    raise OpError("같은 이름의 파일이 있습니다")
            except FileNotFoundError:
                sftp.mkdir(cur)

    def do_rmtree(path):
        n = 0

        def rm(p):
            nonlocal n
            for a in sftp.listdir_attr(p):
                c = join(p, raw(a.filename))
                if is_dir(a):           # lstat 기준 → 심볼릭 링크 폴더는 링크만 삭제
                    rm(c)
                else:
                    sftp.remove(c)
                    n += 1
            sftp.rmdir(p)
            n += 1
        top = to_srv(path)
        if not is_dir(sftp.lstat(top)):    # 폴더를 가리키는 심볼릭 링크 → 대상 내용은 두고 링크만 삭제
            sftp.remove(top)
            return 1
        rm(top)
        return n

    def do_chmod(path, mode, recursive):
        n = 0

        def ch(p):
            nonlocal n
            sftp.chmod(p, mode)
            n += 1
            if recursive and is_dir(sftp.lstat(p)):
                for a in sftp.listdir_attr(p):
                    c = join(p, raw(a.filename))
                    if stat.S_ISLNK(a.st_mode or 0):
                        continue
                    if is_dir(a):
                        ch(c)
                    else:
                        sftp.chmod(c, mode)
                        n += 1
        ch(to_srv(path))
        return n

    def do_chown(path, owner, group, recursive):
        spec = owner + (f":{group}" if group else "")
        if not spec or any(c in spec for c in " /'\"\\"):
            raise OpError("소유자/그룹 이름이 올바르지 않습니다")
        cmd = b"chown " + (b"-R " if recursive else b"") + b"-- " + \
            shlex.quote(spec).encode(enc) + b" " + shlex.quote(path).encode(enc, "replace")
        _, err, code = exec_no_stdin(client, cmd, timeout=30)
        err = err.decode(enc, "replace").strip()
        if code != 0:
            raise OpError(err or "chown 실패 (root 권한이 필요할 수 있음)")

    def do_read(path):
        p = to_srv(path)
        st = sftp.stat(p)
        if (st.st_size or 0) > EDIT_LIMIT:
            raise OpError(f"파일이 너무 큽니다 ({EDIT_LIMIT // 1024 // 1024}MB 초과) — 다운로드해서 여세요", "toobig")
        with sftp.open(p, "rb") as f:
            f.prefetch(st.st_size)
            data = f.read()
        if b"\x00" in data[:8192]:
            raise OpError("바이너리 파일이라 편집할 수 없습니다", "binary")
        try:
            text, lossy = data.decode(enc), False
        except UnicodeDecodeError:
            alt = "cp949" if enc == "utf-8" else "utf-8"
            try:
                text, lossy, enc_used = data.decode(alt), False, alt
                return {"text": text, "mtime": st.st_mtime, "size": st.st_size,
                        "enc": enc_used, "crlf": b"\r\n" in data}
            except UnicodeDecodeError:
                text, lossy = data.decode(enc, "replace"), True
        return {"text": text, "mtime": st.st_mtime, "size": st.st_size, "enc": enc,
                "lossy": lossy, "crlf": b"\r\n" in data}

    def do_write(path, text, file_enc, expect_mtime, force):
        p = to_srv(path)
        try:
            st = sftp.stat(p)
            if expect_mtime and st.st_mtime != expect_mtime and not force:
                raise OpError("편집하는 동안 서버의 파일이 바뀌었습니다", "conflict")
        except FileNotFoundError:
            pass
        try:
            data = text.encode(file_enc or enc)
        except UnicodeEncodeError as e:
            raise OpError(f"{file_enc or enc}로 저장할 수 없는 문자가 있습니다: {e.object[e.start:e.end]!r}")
        with sftp.open(p, "wb") as f:
            f.set_pipelined(True)
            f.write(data)
        return sftp.stat(p).st_mtime

    async def do_get(rid, path):
        f = None
        def open_get():
            nonlocal f
            f = sftp.open(to_srv(path), "rb")
        try:
            await T(open_get)
            size = (await T(f.stat)).st_size
            f.prefetch(size)
            await reply(id=rid, ok=True, size=size)
            while chunk := await T(f.read, CHUNK):
                await ws.send(chunk)
            await reply(id=rid, done=True)
        finally:
            if f is not None:
                await T(f.close)

    async def do_put(rid, path):
        sp = to_srv(path)
        f = None
        finished = False
        received = written = ack = 0
        cause = "완료 전 WS 끊김"
        try:
            def open_put():
                nonlocal f
                f = sftp.open(sp, "wb")
                # ack는 write 반환 뒤 보내며, SSH 채널 창이 역압을 준다.
                # 파이프라인 쓰기 오류는 put_end의 close에서 확인한다.
                f.set_pipelined(True)
            await T(open_put)
            await reply(id=rid, ok=True)
            async for m in ws:
                if isinstance(m, bytes):
                    received += len(m)
                    await T(f.write, m)
                    written += len(m)
                    if written - ack >= 1024 * 1024:
                        ack = written
                        await reply(id=rid, ack=ack)
                elif json.loads(m).get("op") == "put_end":
                    await T(f.close)
                    finished = True
                    await reply(id=rid, done=True)
                    return
        except BaseException as e:
            cause = type(e).__name__
            raise
        finally:
            if not finished:
                print(f"[!] 업로드 중단: {common.diagnostic_text(path)} ({received}B, {cause})")
                try:
                    if f is not None:
                        await T(f.close)
                except Exception:
                    pass
                try:
                    if f is not None:
                        await T(sftp.remove, sp)
                except Exception as e:
                    print(f"[!] 반쪽 파일 삭제 실패: {common.diagnostic_text(path)} "
                          f"({type(e).__name__}: {common.diagnostic_text(e)})")

    try:
        async for msg in ws:
            if not isinstance(msg, str):
                continue
            m = json.loads(msg)
            rid, op = m.get("id"), m.get("op")
            try:
                if op in ("put", "get", "xcopy"):
                    with common.transfer(sess):
                        if op == "put":
                            await do_put(rid, m["path"])
                        elif op == "get":
                            await do_get(rid, m["path"])
                        else:
                            await reply(id=rid, ok=True, **await T(copy_from, m))
                    continue
                if op == "list":
                    path, entries = await T(do_list, m.get("path"))
                    listed = True
                    await reply(id=rid, ok=True, path=path, entries=entries)
                elif op == "walk":
                    await reply(id=rid, ok=True, entries=await T(do_walk, m["path"]))
                elif op == "mkdir":
                    await T(sftp.mkdir, to_srv(m["path"]))
                    await reply(id=rid, ok=True)
                elif op == "mkdirs":
                    await T(do_mkdirs, m["path"])
                    await reply(id=rid, ok=True)
                elif op == "remove":
                    await T(sftp.remove, to_srv(m["path"]))
                    await reply(id=rid, ok=True)
                elif op == "rmdir":
                    await T(sftp.rmdir, to_srv(m["path"]))
                    await reply(id=rid, ok=True)
                elif op == "rmtree":
                    await reply(id=rid, ok=True, count=await T(do_rmtree, m["path"]))
                elif op == "rename":
                    await T(sftp.rename, to_srv(m["from"]), to_srv(m["to"]))
                    await reply(id=rid, ok=True)
                elif op == "chmod":
                    n = await T(do_chmod, m["path"], int(m["mode"]) & 0o7777, bool(m.get("recursive")))
                    await reply(id=rid, ok=True, count=n)
                elif op == "chown":
                    await T(do_chown, m["path"], m.get("owner", ""), m.get("group", ""), bool(m.get("recursive")))
                    await reply(id=rid, ok=True)
                elif op == "read":
                    await reply(id=rid, ok=True, **await T(do_read, m["path"]))
                elif op == "write":
                    mt = await T(do_write, m["path"], m["text"], m.get("enc"), m.get("mtime"), m.get("force"))
                    await reply(id=rid, ok=True, mtime=mt)
                elif op == "find":
                    await reply(id=rid, ok=True, **await T(do_find, m["path"], m["pattern"]))
                elif op == "dlticket":
                    await reply(id=rid, ok=True, token=make_ticket(sess, to_srv(m["path"]), m["path"].rsplit("/", 1)[-1]))
                elif op == "termcwd":
                    await reply(id=rid, ok=True, path=await T(term_cwd, sess))
                else:
                    await reply(id=rid, error=f"unknown op {op}")
            except ConnectionClosed:
                print(f"[!] SFTP {common.diagnostic_text(op)} 실패: ConnectionClosed: WS 끊김")
                raise
            except asyncio.CancelledError:
                print(f"[!] SFTP {common.diagnostic_text(op)} 실패: CancelledError: 취소됨")
                raise
            except Exception as e:
                print(f"[!] SFTP {common.diagnostic_text(op)} 실패: {type(e).__name__}: {common.diagnostic_text(e)}")
                info = {}
                if op == "list" and fallback_error is not None and not listed:
                    info = {"reason": "shell_fallback_failed",
                            "detail": f"SFTP: {fallback_error}\nShell: {str(e) or type(e).__name__}"}
                await reply(id=rid, error=_err(e, client), code=getattr(e, "code", None), **info)
    except ConnectionClosed:
        pass
    finally:
        common.log_ws_close(ws, "SFTP")
        await T(sftp.close)
