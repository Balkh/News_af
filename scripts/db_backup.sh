#!/usr/bin/env bash
# Pamir Post — snapshot the DB to JSON (main file + dated copy, keep 7 days).
set -u
BASE=/home/z/my-project/pamirpost
BK=/home/z/my-project/backups
mkdir -p "$BK"
cd "$BASE"
python -c "import django" 2>/dev/null || pip install -q -r "$BASE/requirements.txt"
python manage.py shell -c "from news.models import Article; assert Article.objects.count() > 0" 2>/dev/null || {
  echo "[backup] DB unhealthy, restoring first"
  bash /home/z/my-project/scripts/db_restore.sh >/dev/null 2>&1
}
python manage.py dumpdata --natural-foreign --natural-primary \
  -e contenttypes -e auth.permission -e sessions -e admin.logentry \
  -o "$BK/pamirpost_data.json" >/dev/null 2>&1
D=$(date +%Y%m%d)
cp "$BK/pamirpost_data.json" "$BK/pamirpost_$D.json" 2>/dev/null
ls -t "$BK"/pamirpost_20*.json 2>/dev/null | tail -n +8 | xargs -r rm -f
N=$(python -c "import json;print(len(json.load(open('$BK/pamirpost_data.json'))))" 2>/dev/null)
S=$(du -h "$BK/pamirpost_data.json" | cut -f1)
echo "[backup] objects=$N size=$S file=$BK/pamirpost_data.json"
