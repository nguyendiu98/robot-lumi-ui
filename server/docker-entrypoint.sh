#!/bin/sh
set -e

# Đảm bảo các thư mục cache và storage tồn tại với quyền tối thiểu an toàn (775)
mkdir -p /var/www/html/storage/framework/sessions \
         /var/www/html/storage/framework/views \
         /var/www/html/storage/framework/cache \
         /var/www/html/storage/logs \
         /var/www/html/bootstrap/cache

chown -R www-data:www-data /var/www/html/storage /var/www/html/bootstrap/cache 2>/dev/null || true
chmod -R 775 /var/www/html/storage /var/www/html/bootstrap/cache 2>/dev/null || true

# Tự động tạo file .env nếu chưa có
if [ ! -f /var/www/html/.env ] && [ -f /var/www/html/.env.example ]; then
    cp /var/www/html/.env.example /var/www/html/.env
fi

# Khóa đồng bộ để tránh laravel-app và mqtt-worker cùng chạy composer install song song
LOCK_DIR="/var/www/html/storage/framework/.composer_install.lock"
if [ ! -f /var/www/html/vendor/autoload.php ]; then
    if mkdir "$LOCK_DIR" 2>/dev/null; then
        trap 'rmdir "$LOCK_DIR" 2>/dev/null || true' EXIT
        echo "[*] Chưa có vendor/autoload.php -> Đang tự động cài đặt Composer dependencies..."
        composer install --no-interaction --prefer-dist --optimize-autoloader
        rmdir "$LOCK_DIR" 2>/dev/null || true
        trap - EXIT
    else
        echo "[*] Đang chờ container chính hoàn tất composer install..."
        i=0
        while [ ! -f /var/www/html/vendor/autoload.php ] && [ "$i" -lt 120 ]; do
            sleep 1
            i=$((i + 1))
        done
    fi
fi

# Sinh APP_KEY nếu trường APP_KEY trong .env đang trống
if [ -f /var/www/html/.env ] && grep -q '^APP_KEY=$' /var/www/html/.env; then
    php artisan key:generate --force || true
fi

exec "$@"
