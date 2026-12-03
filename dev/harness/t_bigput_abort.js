// 업로드 중 업로드 WS 끊기(취소) → 반쪽 파일 삭제 확인(12/03 SPEC_UPLOAD 4). lib.js 앞에 붙임, 앞에 const MB=…; 가짜 sshd 2222 필요
const s = await openFake();
setSide('sftp'); await until(() => s.sftp && s.sftp.cwd, 5000, 'sftp');
const sp = s.sftp;
await sp.list('/home/test', true);
const part = new Uint8Array(1 << 20);
const file = new File(Array(MB).fill(part), 'big.bin');
let res = null;
const x = sp.addXfer('⬆', 'big.bin');
const fail0 = x.fail.bind(x);
x.fail = (m) => { res = { fail: m }; return fail0(m); };
setTimeout(() => x.onCancel && x.onCancel(), 3000);
await sp.uploadJob([{ file, rel: 'big.bin' }], '/home/test', x);
await W(3000);
await sp.list('/home/test', true);
return { res, leftover: sp.entries.some((e) => e.name === 'big.bin') };
