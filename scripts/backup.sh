#!/bin/sh
# Sao lưu database + file tải lên, giữ 14 bản gần nhất.
# Chạy tay:   sh scripts/backup.sh
# Tự động 2 giờ sáng mỗi ngày (crontab -e):
#   0 2 * * * cd /home/<user>/trungnam-matheducation && sh scripts/backup.sh >> backups/backup.log 2>&1
set -eu
cd "$(dirname "$0")/.."
KEEP=14
DIR=backups
STAMP=$(date +%Y%m%d-%H%M)
mkdir -p "$DIR"

docker compose exec -T db pg_dump -U tnme -d tnme -Fc > "$DIR/db-$STAMP.dump"
docker compose exec -T api tar -czf - -C /app uploads > "$DIR/uploads-$STAMP.tar.gz"

# Xoá bản cũ, chỉ giữ $KEEP bản mới nhất mỗi loại
for kind in db uploads; do
  ls -1t "$DIR"/$kind-* 2>/dev/null | tail -n +$((KEEP + 1)) | xargs -r rm -f
done
echo "$(date '+%F %T') xong: $DIR/db-$STAMP.dump"

# Khôi phục (khi cần):
#   docker compose exec -T db pg_restore -U tnme -d tnme --clean --if-exists < backups/db-YYYYMMDD-HHMM.dump
#   docker compose exec -T api tar -xzf - -C /app < backups/uploads-YYYYMMDD-HHMM.tar.gz
