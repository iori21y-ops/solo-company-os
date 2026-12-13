# 적용 내역 (2026-12-10 Claude)
- A cadam 8ca14df: ops/daily_report.sh /sbin/mount, /usr/bin/python3→_shared/bin/python3 (8줄)
- B cadam 4524d17: check/golden/rent_ledger_reload.py PY=sys.executable, ledger_confirm_rules.sh 2줄 _shared python / cadam 5fac83b: ops/launchd ledger-confirm·rent-ledger-reload plist 사본 + ~/Library/LaunchAgents 동일 수정, bootout/bootstrap 완료
- C content-engine d397fce: shorts_scripts.py "no usable plan" 3회 후 포기(fail_limit), 그 밖 18회
- D cadam-erp bee05cb: scripts/auto-estimate-tick.sh created:0 & ok:false 없으면 로그 생략, summary _shared python
- E content-engine 4bf542c + ~/Library/LaunchAgents: shorts-picks StartInterval 300, bootout/bootstrap 완료 / cadam 5fac83b batch3.yaml 설명
- G cadam 399efa6: manual.yaml job_quiet_ok com.cadam.auto-estimate: null
- F cadam 709955b + LaunchAgents: log-ingestion-watch 09:07→09:17 / content-engine 0d03c88 + LaunchAgents: monthly-roundup 5일 09:10→09:28, 둘 다 재등록
- F 미적용: deep-weekly/s1-thu/s1-sat 07:05→07:16 (Claude 판단: 실제 오류 0건, 최대 25분 실행이라 07:16 시작 시 07:35 종합뉴스 초안과 겹칠 수 있음)
