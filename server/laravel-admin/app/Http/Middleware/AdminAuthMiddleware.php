<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class AdminAuthMiddleware
{
    /**
     * Xác thực quyền quản trị và điều khiển robot.
     */
    public function handle(Request $request, Closure $next): Response
    {
        $expectedKey = (string) config('lumi.admin_api_key', '');

        // 1. Kiểm tra nếu người dùng đã đăng nhập session
        if ($request->user()) {
            return $next($request);
        }

        // 2. Kiểm tra Header X-Admin-Key, X-Robot-Token hoặc Bearer Token (KHÔNG chấp nhận api_key trên URL)
        $providedKey = $request->header('X-Admin-Key')
            ?? $request->header('X-Robot-Token')
            ?? $request->bearerToken();

        if ($expectedKey !== '' && is_string($providedKey) && $providedKey !== '' && hash_equals($expectedKey, $providedKey)) {
            return $next($request);
        }

        // 3. Cho phép truy cập trực tiếp từ loopback nội bộ khi không đi qua proxy bên ngoài
        $clientIp = $request->ip();
        $forwardedFor = $request->header('X-Forwarded-For');
        if (in_array($clientIp, ['127.0.0.1', '::1'], true) && empty($forwardedFor)) {
            return $next($request);
        }

        if ($request->expectsJson() || $request->is('api/*')) {
            return response()->json([
                'error' => 'Unauthorized: Yêu cầu khóa xác thực quản trị (X-Admin-Key / X-Robot-Token).'
            ], 401);
        }

        return redirect()->route('dashboard')->with('error', 'Từ chối truy cập: Bạn không có quyền thực hiện lệnh điều khiển robot.');
    }
}

