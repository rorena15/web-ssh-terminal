# 진행표 — 기능 완비 + GUI 압도

목표(사용자 결정 2026-11-03): 기준 도구의 기능 100% 보유 + GUI 가독성·편의성 압도. 모든 기능을 넣되 ⚙설정 "기능 표시"에서 쓸 것만 노출.
기능별 격차·근거는 `GAP.md`(Claude 초안 + agy 2회 교차 검증, 2026-11-03). 시험 도구는 `../dev/`.

## 단계와 상태
| 단계 | 내용 | 상태 |
|---|---|---|
| 0 | 버그: 하이라이트 유령색, 접속 완료 시 모니터링 동기화, 로그 OSC/ST 분할, 비밀번호 창 큐 | ✅ 구현·시험 |
| 1A | 터미널 검색, 붙여넣기 미리보기·위험 명령 경고, 탭 이름·순서·활동 표시, 명령 팔레트, 색 라벨, 기능 표시 설정, SFTP 정렬·숨김·드래그 다운로드, F11, 로그 타임스탬프, 방향키, 사이드바·터널 배지, 호스트 키 교체 화면 | ✅ 구현·시험(`t_1a.js`) |
| 1B | 비밀번호 저장(DPAPI)+RDP 원클릭, 터널 자동 시작, 원격 포워딩, MultiExec, 매크로, Telnet, Serial, SFTP 단독, .ppk·에이전트, 내보내기, 폴더 모두 열기, 로그인 후 명령 | ✅ 구현·시험 (Serial은 실제 COM 장치 미시험) |
| 2 | 점프 호스트 사슬·다중 홉, FTP, VNC(noVNC), 프록시, 키 생성기, TFTP·HTTP 서버, 포트 스캐너, 세션별 터미널 설정, 단축키 설정, 유휴 방지, 터미널 잠금, SFTP 검색 | ✅ 구현·시험(가짜 FTP·VNC 서버) |
| 3 | Mosh(WSL), Rlogin, X11(VcXsrv), 탭 분리, 팝업 터미널(Ctrl+Alt+M), diff, SCP 모드, 이 PC↔원격 두 칸 탐색기, `--session`·바탕화면 바로가기 | 🟡 구현됨. 시험 완료: 이 PC 탭·Rlogin·diff(`t_3.js`), 전역 단축키 등록·해제. 미시험: Mosh·X11(외부 프로그램 필요), 탭 분리, SCP 모드 |
| 4 | 브라우저 내 RDP, XDMCP, 내장 SSH 서버, 패킷 캡처 | ❌ 하지 않음 (2026-11-04 사용자 결정: RDP는 mstsc 실행+SSH 터널 중계 유지, 나머지도 불필요) |

## 리뷰
- 2026-11-03 0~3단계 변경(+4729줄)을 agy(gemini-4-argon-high)·Codex(gpt-6-astra)가 각자 독립 보안 리뷰 → 확인된 결함 20건 + 원격 모드 5건, 오탐 1건. `REVIEW_2026-11-03.md`. 사용자 승인 후 같은 날 25건 모두 수정, 기존 시험(smoke·1A·3) + 수정별 시험 통과. 재리뷰(agy·Codex) 후 회귀·잔여 9건 추가 수정·시험. 남은 항목은 REVIEW 문서 끝.
- 관련 Claude 메모리 사본: `memory/` (협업 방식·이 프로젝트 기록)

- 2026-11-04 잔여 5건(N8·#1·#9·#15·#17) 수정 → Codex·agy 리뷰 → 확인된 결함 D1~D5를 개정 역할(agy 시험 작성 → Codex 구현 → Claude 통합)로 수정·시험. `REVIEW_2026-11-03.md` 끝, 명세 `SPEC_D1-D5_2026-11-04.md`.

## 다음에 이어서 할 일
1. ✅ 11/4 잔여 항목 수정·시험 완료(Codex 구현분 agy 리뷰 결과는 REVIEW 문서). 실환경 미시험: mstsc로 127.77.x.y 접속·자격 증명 자동 사용, 실제 VcXsrv `-auth`(설치 승인 필요)
1-1. 앱 종료 후 `build\apply.ps1`로 새 exe 교체 (빌드는 `build/dist`에 있음)
2. 3단계 미시험 항목 시험
3. ~~4단계~~ 취소 (11/4 결정)
4. ✅ README 기능 목록 갱신 (11/4)
5. GUI 개선 — agy가 UI 메인 리뷰어(스크린샷 판정), Codex 구현, 개선 전 화면 투어 `dev/harness/ui_tour.js`
   - 11/4 시안 A~E 중 **E안 채택**(`docs/design/E_layout.html`). 1단계(배치·디자인, 기존 기능만) 명세 `docs/SPEC_GUI_E1_2026-11-04.md` → ✅ 11/4 통합(브랜치 `feat/gui-e1`, 시험 `dev/harness/t_gui_e1.js`)
   - 2단계(새 기능: 서버 정보 띠, 하단 도크, 스니펫, 명령 기록, 응답 시간 등) ⏸ 11/5 구현·시험 도중 중단 — 상태는 `docs/wip/README.md`(로컬 전용)

## 보안 (2026-11-04 진단 → 수정 진행표)
| 단계 | 상태 |
|---|---|
| 1차 진단 `docs/SECURITY_AUDIT_2026-11-04.md`, CVE·CWE `docs/SECURITY_CVE_CWE_2026-11-04.md` | ✅ |
| 1차 수정 (높음 1·2·3, 중간 5·11) `docs/SPEC_SEC_H_2026-11-04.md` | ✅ 커밋 2011b8b |
| 2차 수정 (N1 로컬 토큰, N4 CONNECT, 감사 6 RDP, 7 바로가기, 15 option) | ✅ 11/5 Codex 구현·agy 시험 34/34·agy·Claude 리뷰(중간 2건 추가 수정) |
| Python 업그레이드(N2·N3 CVE-2026-3276) | ✅ 11/5 3.14.10, 빌드 전용 가상환경 build/.venv(PyInstaller 6.22.3 — 6.21은 Tcl 9 zipfs 미지원으로 exe 시작 실패) |
| 남은 중간: 4 DNS 리바인딩, 8 HTTP 공유 심볼릭 링크, 9 응답 크기 제한, 10 동시 작업 제한 / 낮음: 12·13·14(2차에 일부)·N5 | ⏳ v1.0.0 알려진 문제로 공개. 4번은 기본 토큰 도입으로 --no-token 개발 모드에만 해당 |
| exe 재빌드 | ✅ 11/5 build(2), `build/.venv/Scripts/python.exe build/build_exe.py` |

## v1.0.0 릴리즈 (2026-11-05 사용자 결정)
순서: 라이선스 → README·스크린샷 → 보안 2차 + Python 3.14.6 → exe 빌드 → 공개 전 점검(히스토리 내부 정보) → 공개 전환 → 태그 v1.0.0·릴리즈(zip)
| 항목 | 상태 |
|---|---|
| GPL-3.0-or-later 등록 (LICENSE, 앱 라이선스 창) | ✅ 커밋 8887923 |
| README 영어·한국어 + 스크린샷 6장 `docs/SPEC_README_2026-11-05.md` | ✅ 11/5 — 스크린샷 5장(Codex 도구 `dev/harness/readme_*`, Claude 촬영·확인, agy flash 판정), README 초안 Codex(agy argon 한도로 대체)·Claude 검토 |
| 보안 2차 수정, Python 3.14.10 | ✅ 11/5 |
| 공개 전 점검: 히스토리·내부 이름 | ✅ 11/5 공개 저장소는 새 히스토리(커밋 1개), 전체 기록은 비공개 rorena15/web-ssh-terminal-history. 내부 문서(명세·리뷰·메모리 사본·시안)는 추적 제외, 화면 예시·저장소 식별자에서 내부 이름 제거 |
| exe 빌드 → zip → GitHub 릴리즈 v1.0.0, 저장소 공개 | ✅ 11/5 공개 저장소 rorena15/web-ssh-terminal(새로 만듦, 커밋 1개·noreply), 릴리즈 v1.0.0 + W.S.T-v1.0.0-win64.zip(SHA-256 ac42be4a…, 업로드본 해시 일치). 옛 비공개 저장소는 web-ssh-terminal-old로 이름 변경 |

## v1.1 준비 (2026-11-13~)
| 항목 | 상태 |
|---|---|
| RDP 실행 시 Windows "RDP 파일" 보안 확인 창 제거: 기본 `mstsc /v:` 명령줄, 클립보드 끔·드라이브 연결만 .rdp 파일(설정 화면 안내) | ✅ 11/13 Codex 구현, Claude 검증(t_rdp_launch 17/17, t_d234 7/7, t_e18 8/8, t_fix_1104 22/22, 사용자 실제 접속 확인), agy 리뷰 중간 1건 수정·재리뷰 해소. 미커밋 |
| mstsc 창 앞으로 가져오기: 감시 20초, 대화상자 우선, 발견 후 1.5초 재시도, 실패 시 작업 표시줄 깜빡임 (원인: 콜드 스타트 때 창이 3초 감시 뒤에 떠 WST 창 뒤에 숨음) | ✅ 11/13 위와 같음 |
| 기록만(낮음): /v: 방식은 비밀번호 미저장 세션의 사용자 이름 미리 채우기 없음 · Default.rdp 설정을 따름 · 기본 timeout=3 감시가 후보 발견 시 0.5+1.5초로 짧아지거나 최대 1.5초 넘을 수 있음(agy) · screen이 빈 값이면 창 모드(기존과 같음) | ⏳ |
| exe 재빌드 | ✅ 11/13 v1.1.0 build(4) |
| SECURITY.md(보안 요약·알려진 문제·제보 방법), 이슈 템플릿, 비공개 취약점 제보 켜기 | ✅ 11/13 |
| 외부 보안 진단(11/13, 11건) 코드 대조 검증 → 원격 모드 제거 결정, B1에서 02·04·06·07·08 수정(원격 모드 제거로 01·11 해당 없음) | ✅ 11/13 · 남은 03·05·09·10은 아래 기록 |
| 수정 묶음 B1 `docs/SPEC_B1_2026-11-13.md`: 원격 모드·로컬 CA 제거(루프백 HTTP), Host 검사, 이전 CA 정리 안내·`--remove-legacy-ca`, websockets<17.4 실행 거부, 파일 서버 기본 127.0.0.1, 다운로드 티켓 1회용, README 반영 | ✅ 11/13 agy 시험(수정 전 9/21 실패 확인 → 수정 후 31/31)·Codex 구현·agy 리뷰 중간 2건 수정·재리뷰 해소, 회귀 시험 t_rdp_launch·t_d234·t_e18·t_fix_1104·t_sec2(34)·t_sec_h·t_x11·t_d1_x11·t_smoke·t_1a 통과. 미커밋 |
| B1 기록만(낮음): Host 대소문자 정규화·중복 Origin 헤더 시 500 · `--host ::1` 실행 중 탐지 · 실행 중 본인 확인이 본문 문자열 비교 · "아니요" 선택 시 CA 계속 남음(README에 제거 명령 안내) · 진단 03·05·09·10 · 모듈의 LOCAL_MODE 검사 정리 | ⏳ |
| 업그레이드 실측(1.0 → 1.1, 이 PC): 이전 CA 제거 확인 창·Windows 인증서 삭제 확인 창 → 신뢰 루트·certs 정리, http://127.0.0.1:8022 기동 | ✅ 11/13 · SFTP 끌어 내려받기 실제 동작은 사용자 확인 대기 |
| GitHub 릴리즈 v1.1.0 + W.S.T-v1.1.0-win64.zip | ✅ 11/13 (SHA-256 f2a866b8…92e2e172, 공개 링크에서 내려받은 파일 해시 일치) |
| v1.1.1: SFTP 끌어 내려받기 수정 — ① Chrome이 끌기 요청을 "invalid referrer"로 취소해 "조직에서 차단함"(v1.0부터, 원인 `Referrer-Policy: no-referrer` → `same-origin`) ② 같은 파일을 다시 끌면 404(v1.1 회귀, 1회용 링크를 화면이 재사용) ③ 여러 개 동시에 끌면 일부 500 "Channel closed"(세션마다 내려받기 채널 하나·직렬화) ④ 탭 종료 때 내려받기 채널·남은 링크 정리, 링크 목록 잠금. 실사용에서 실패 뒤 Chrome 창이 입력을 받지 않음 | ✅ 11/13 원인은 진단용 Chrome `--enable-logging --v=1` 로그로 확인, 사용자 실제 끌기 확인. Codex 구현(헤더 1줄은 Claude), `t_dlout.js`·`t_dlclose.py` 수정 전 실패 → 수정 후 통과, t_b1 31/31, t_smoke. 리뷰: Codex(헤더·전체) 중간 1건, agy 중간 2건(1건은 코드 확인 결과 낮음) 수정·재리뷰 지적 없음 |
| GitHub 릴리즈 v1.1.1 + W.S.T-v1.1.1-win64.zip (build 6) | ✅ 11/13 (SHA-256 e8bd1ee2…5e5c7375, 공개 링크에서 내려받은 파일 해시 일치) |
| v1.2 자동 업데이트(`docs/SPEC_UPDATE_2026-11-13.md`, 로컬 전용): 하루 한 번 확인 → 바뀐 파일만 Range로 받기 → Ed25519 서명 manifest·SHA-256 검증 → 종료 시 staging exe가 백업·교체·검증(실패 시 복구), 설정 켬/끔·지금 확인. CI(`.github/workflows/release.yml`): 태그 push → Windows 빌드·zip·manifest → `release` 환경 승인 → 서명·릴리즈 | ✅ 11/13 코드 통합·커밋(푸시는 키 설정 뒤). agy 시험 t_update 85/85(시험 결함 3곳 Claude 수정), t_update_lock 10/10(Claude), frozen exe 교체 실측 3회 성공. 리뷰 agy·Claude 1차 10건·2차 4건 수정 |
| v1.2 남은 일: ~~키 생성·Secret 등록·공개키·release 환경·오프라인 예비 키(11/13 완료)~~, 토큰 재발급은 하지 않음(위험 수용, docs/wip), 첫 CI 실행(빌드 동일성·Python 3.14.10 러너), `docs/release-notes/v1.2.0.md`, 버전 1.2.0 | ⏳ |
| GitHub 릴리즈 v1.2.0(CI 첫 릴리즈, build 7, 승인 후 서명) | ✅ 11/13 (zip SHA-256 3e327f65…de249e3). 공개 링크에서 받은 manifest 서명이 앱 공개키(주 키)로 검증됨, zip 오프셋으로 꺼낸 229개 파일 해시 일치, v1.1.1 위 직접 설치 → 실행·첫 업데이트 확인 state=latest. 첫 CI는 한글 출력 인코딩 오류로 실패 → PYTHONUTF8 |
| v1.2 기록만(낮음): 8.3 짧은 경로·대소문자 비교, 적용 모드 경로 resolve TOCTOU(같은 사용자 권한 필요), 소스 실행 화면 버전 "확인 중…", 서명 job의 cryptography 해시 미고정 | ⏳ |
| 다음: 여러 파일 끌기를 낱개로 받기(놓은 탐색기 폴더를 서버가 찾아 SFTP로 저장) | ⏳ 설계 전 |
| v1.1.1 기록만(낮음): 같은 출처 Referer에 토큰이 실릴 수 있음(첫 로드 하위 리소스, `tree.js` 분리 창 경로가 토큰을 URL에 다시 넣음 — 받는 쪽은 같은 서버) · 파일 오류(없음·권한)에도 내려받기 채널을 닫고 1회 재시도 · 링크 요청 실패 시 4분간 "잠시 후 다시 끌어 보세요"만 표시 · 큰 파일 여러 개를 끌면 뒤 요청이 기다리고 파일 전체가 메모리에 올라감(스트리밍은 다음) | ⏳ |

## 메뉴 개편 (2026-11-17~) `docs/SPEC_MENU_2026-11-17.md`
| 항목 | 상태 |
|---|---|
| 사용자 결정: 대분류 파일·터미널·보기·네트워크·보안·도움말, 도움말에서 라이선스 제거·사용법 추가, 버전 정보 실행 환경 줄 제거, 탭 명령은 우클릭·메뉴바 중복, 툴바 [도구]는 구현 뒤 판단 | ✅ 11/17 |
| 명세·사용법 본문(부록 A) | ✅ 11/17 Claude |
| 구현(worktree feat/menu) | ✅ 11/17 Codex, 사용법 SCP 문구는 Claude 수정(자동 전환이 실제 동작) |
| 명세 기반 시험 t_menu.js | ✅ 11/17 agy 작성, 수정 전 9/10 실패 → 수정 후 9 통과·1 건너뜀. Claude t_menu_feat.js(기능 끔·키 누수·포커스) 통과, 회귀 7개 통과 |
| 리뷰 | ✅ 11/17 agy 4건 + Claude 5건 → 사용자 승인 범위(R0 이름 "네트워킹", R1~R6) Codex 수정, agy 재리뷰 6건 모두 해결·새 결함 없음, 시험 9개 재통과 |
| 툴바 [도구] | ✅ 11/17 유지(네트워킹+보안 같은 정의 공유) |
| 통합(원본 반영) | ✅ 11/17 원본에서 t_menu·t_menu_feat·t_help·t_smoke 통과, 커밋 def741f |
| GitHub 릴리즈 v1.3.0(CI, build 7, 승인 후 서명) | ✅ 11/17 (zip SHA-256 652c5fc7…0a24fe9b). 공개 링크에서 받은 manifest 서명이 앱 공개키로 검증됨(1.2.0 대비 버전 상향 통과), zip 오프셋으로 꺼낸 229개 파일 해시 일치, zip 안 version_info 1.3.0·build 7, 메뉴 변경 포함 확인. releases/latest = v1.3.0 |
| 기록만(낮음) | ⏳ 비밀번호 저장소 목록이 설정 버튼 위치에 뜸, 하위 메뉴 hover 열림 지연 없음, t_font의 uiScaleChanged 검사는 예전 라벨을 찾아 항상 false(합격 판정엔 미포함, 기존부터) |
| 다음 안건: Chrome 의존성 제거 검토 | ⏳ 메뉴 개편 후 |

## 업데이트 알림·승낙 (2026-11-19~) `docs/SPEC_UPDATE_CONSENT_2026-11-19.md`
| 항목 | 상태 |
|---|---|
| 사용자 결정: 몰래 설치 대신 알림 → 승낙 후 내려받기, 버튼 4개(지금 재시작해서 설치·종료할 때 설치·나중에·이 버전 건너뛰기), 설정 3단계(알림 후 설치 기본·자동·확인 안 함) | ✅ 11/19 |
| 명세 | ✅ 11/19 Claude |
| 구현(worktree feat/update-consent) | ✅ 11/19 Codex 1차 + 좁은 수정 1회(시험 주입 인수·manual 알림·_status 갱신) |
| 명세 기반 시험 t_update_consent.py | ✅ 11/19 agy 작성, 수정 전 22/25 실패 → 52/52 통과(시험 결함 3곳 Claude 수정: zip 기록 초기화·saveSettings 정적 확인·FROZEN 버전 읽기). 기존 t_update 85·lock 10·keys 17 통과(t_update는 updateMode=auto 지정). 화면 t_update_banner.js(Claude) 통과, t_help·t_menu 회귀 통과 |
| 변경 내용 표시(명세 7절, 사용자 추가 요청): 서명된 manifest의 notes → 띠 요약·앱 안 창 | ✅ 11/19 Codex 구현, agy 시험 t_update_notes 21/21(명시 파일 없음 실패로 1곳 Claude 갱신), 화면 t_update_notes_ui(Claude) |
| 리뷰(보안 → agy·Claude 각자) | ✅ 11/19 1차: 재시작 경쟁(중간, 둘 다)·띠 고착·prefs 잠금 수정. 2차: A 재시작 직후 확인 끼어듦(중간)·C·D·E·F 수정, B(CRLF) 사실 아님. agy 재확인 5건 해결·새 결함 없음 |
| 기록만(낮음) | ⏳ --relaunch인데 대기 전 단계 실패면 다시 안 띄움, update._mode()가 설정 옮기기 규칙 중복, 재시작 확인 창이 창마다 뜸 |
| 통합·릴리즈 v1.4.0 | ✅ 11/19 로컬 exe 빌드(build 7) 실측: 시작·v1.4.0·notify 기본·잘못된 입력 거부·실제 GitHub 확인 latest. main 커밋 38ac679, 태그 v1.4.0 push → CI(release 환경 승인 필요) |
| GitHub 릴리즈 v1.4.0(CI, build 7, 승인 후 서명) | ✅ 11/19 (zip SHA-256 f2745df4…6dd1c2d0). 공개 링크에서 받은 manifest 서명이 앱 공개키로 검증됨(1.3.0 대비 버전 상향 통과), zip 오프셋으로 꺼낸 229개 파일 해시 일치, zip 안 version_info 1.4.0·build 7, manifest notes(ko 905자·en 1335자) 포함 확인. releases/latest = v1.4.0. 새 버전 내려받기→재시작 설치 실측은 다음 릴리즈 때 |

## 큰 파일 업로드 끊김 (2026-12-03~) `docs/SPEC_UPLOAD_2026-12-03.md`
| 단계 | 상태 |
|---|---|
| 원인 실측 | ✅ 12/03 Claude: ① 업로드 데이터 뒤 pong 지연 → WS 1011 ping timeout ② OpenSSH 9.9 `ieof packet referred to nonexistent channel` → SSH 전체 끊김(paramiko shutdown EOF 송신 경쟁, 안 쓰는 exec stdin GC) ③ 터미널 종료가 전송 중 SSH를 닫음 |
| 구현(worktree fix/upload-flow) | ✅ 12/03 Codex 3회(1차 + 리뷰 반영 + ieof 원인 수정) |
| 리뷰(Codex 작성 → agy) | ✅ 12/03 agy 2회·Claude: 비파이프라인 쓰기 속도·루프 막는 SSH 닫기·종료 원인 경쟁 수정, 나머지 낮음 기록 |
| 검증 | ✅ 12/03 가짜 sshd: 셸 exit 중 업로드·1.5GB·취소 시 반쪽 삭제·t_dlout·t_dlclose·t_smoke 통과. 실서버(OpenSSH 9.9p1) 1.2GB 431초 성공(rekey 2회). t_sftp_failure는 수정 전부터 실패(기존) |
| 기록만(낮음) | ⏳ SCP 쓰기 즉시 실패 시 EOF 경쟁 잔존, exec_no_stdin stderr 2MB 초과 시 막힘(기존과 같음), T() shield 취소 지연, fsadapt·ftpconn 세션 지연 닫기 없음, t_sftp_failure 기존 실패 |
| 커밋·릴리즈 v1.4.1 | ✅ 12/03 main 38f686d, 태그 v1.4.1 → CI build 성공·release 승인 후 서명. 공개 링크에서 받은 manifest 서명 앱 공개키로 검증(1.4.0 대비 상향), zip 안 229개 파일 해시 일치, exe FileVersion 1.4.1, notes ko 754자·en 1217자. zip SHA-256 0ca365ed… |

## 시리얼 입력 지연 수정 (2026-12-30)

| 항목 | 상태 |
|---|---|
| 원인 | 동기 핸들이라 읽기 대기(200ms) 동안 쓰기가 막힘. 쓰기 결과를 확인하지 않아 전송 실패를 알 수 없음 |
| 구현(Claude) | ✅ overlapped I/O, 끝까지 보내기·실패 알림, 쓰기 분리(탭 닫기 바로 반영), 붙여넣기에도 CR+LF, 탭 메뉴 'Break 보내기' |
| 검증 | ✅ 실제 스위치 콘솔(FTDI, 9600): 에코 중앙 95ms(최대 686) → 23ms(최대 24), 3300바이트 붙여넣기 누락 없음, 붙여넣기 중 닫고 다시 열기 0.21초(`dev/harness/t_serial.py`) |
| 알게 된 것 | 진행 중인 쓰기를 CancelIoEx로 끊으면 FTDI 드라이버가 다음에 연 포트까지 응답하지 않음 → 제한 시간까지 기다렸다 닫음 |
| 미확인 | 실제 장비로 Break, 흐름 제어로 멈춘 상태, 사용 중 케이블 뽑기, FTDI 외 칩 |
| 커밋·릴리즈 v1.4.2 | ✅ 12/30 main acbe62f, 태그 v1.4.2 → CI build 성공·release 승인 후 서명. 공개 링크에서 받은 manifest 서명을 앱 공개키로 검증, zip 안 229개 파일 해시 일치 |
