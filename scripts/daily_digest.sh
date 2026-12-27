#!/usr/bin/env bash
# Pamir Post — protected morning digest: ensure DB health, then send digest.
set -u
OUT=$(bash /home/z/my-project/scripts/db_restore.sh 2>&1)
echo "$OUT"
cd /home/z/my-project/pamirpost
python manage.py send_digest
RC=$?
bash /home/z/my-project/scripts/db_backup.sh >/dev/null 2>&1
echo "DIGEST_RC=$RC"
