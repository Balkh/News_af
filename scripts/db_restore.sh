#!/usr/bin/env bash
# Pamir Post — restore DB health after a sandbox reset (idempotent).
set -u
BASE=/home/z/my-project/pamirpost
BK=/home/z/my-project/backups
cd "$BASE"
python -c "import django" 2>/dev/null || pip install -q -r "$BASE/requirements.txt"

STATUS="ok"
python manage.py shell -c "
from news.models import Article, Subscriber
print('articles:', Article.objects.count())
print('subscribers:', Subscriber.objects.count())
" 2>/dev/null | tee /tmp/pp_health.txt
if ! grep -q "articles: [1-9]" /tmp/pp_health.txt; then
  STATUS="restored"
  echo "[restore] DB missing/empty -> migrating + loading backup"
  python manage.py migrate --noinput >/dev/null 2>&1
  BKFILE=$(ls -t "$BK"/pamirpost_*.json 2>/dev/null | head -1)
  if [ -n "${BKFILE:-}" ]; then
    echo "[restore] loading: $BKFILE"
    python manage.py loaddata "$BKFILE" >/dev/null 2>&1
  fi
  python manage.py seed >/dev/null 2>&1 || true
  python manage.py shell -c "
from news.models import Article, Subscriber
print('articles:', Article.objects.count())
print('subscribers:', Subscriber.objects.count())
" 2>/dev/null | tee /tmp/pp_health_after.txt
  grep -q "articles: [1-9]" /tmp/pp_health_after.txt && echo "[restore] SUCCESS" || echo "[restore] FAILED"
fi
echo "STATUS=$STATUS"
