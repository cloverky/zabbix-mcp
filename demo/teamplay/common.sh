# 똑똑 데모 공통: 작업용 복사본(~/work/teamplay-agent)과 배포 기다리기
W=$HOME/work/teamplay-agent      # 에이전트가 고치는 곳 (GitHub 와 연결)
LIVE=$HOME/teamplay-agent         # GitHub Actions 가 배포하는 곳 (건드리지 않음)
PUSH_REMOTE=git@github-teamplay-rw:cloverky/teamplay-agent.git
kst() { TZ=Asia/Seoul date '+%m-%d %H:%M:%S'; }
sync_main() { git -C "$W" fetch -q origin main && git -C "$W" checkout -q main && git -C "$W" reset -q --hard origin/main; }
push_main() { git -C "$W" push -q "$PUSH_REMOTE" main && git -C "$W" fetch -q origin main; }
# GitHub Actions 가 서버에 새 커밋을 배포하고 컨테이너를 다시 띄울 때까지 기다려요 (최대 4분)
wait_deploy() {
  local want; want=$(git -C "$W" rev-parse HEAD)
  echo "[$(kst)] GitHub 에 올림 → Actions 배포 기다리는 중 ($(git -C "$W" log -1 --format='%h %s'))"
  for _ in $(seq 1 48); do
    if [ "$(git -C "$LIVE" rev-parse HEAD 2>/dev/null)" = "$want" ] && \
       [ "$(docker inspect -f '{{.State.Running}}' teamplay-agent 2>/dev/null)" = true ]; then
      sleep 3; echo "[$(kst)] 배포 완료: 서버가 $(git -C "$LIVE" log -1 --format='%h') 로 다시 떴어요"; return 0
    fi
    sleep 5
  done
  echo "[$(kst)] 4분 안에 배포가 안 끝났어요. GitHub Actions 화면을 확인해 주세요"; return 1
}
