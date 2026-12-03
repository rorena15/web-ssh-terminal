// 큰 파일 업로드(12/03 명세 SPEC_UPLOAD): 화면 uploadJob 경로. lib.js 앞에 붙임, 앞에 const MB=…; 가짜 sshd 2222 필요
const s = await openFake();
setSide('sftp'); await until(() => s.sftp && s.sftp.cwd, 5000, 'sftp');
const sp = s.sftp;
await sp.list('/home/test', true);
const part = new Uint8Array(1 << 20);
for (let i = 0; i < part.length; i++) part[i] = i & 255;
const file = new File(Array(MB).fill(part), 'big.bin');
const t0 = performance.now();
let res = null;
const x = sp.addXfer('⬆', 'big.bin');
const ok0 = x.ok.bind(x), fail0 = x.fail.bind(x);
x.ok = (m) => { res = { ok: m }; return ok0(m); };
x.fail = (m) => { res = { fail: m }; return fail0(m); };
await sp.uploadJob([{ file, rel: 'big.bin' }], '/home/test', x);
return { res, sec: Math.round((performance.now() - t0) / 1000) };
