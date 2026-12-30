<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\Api\KnowledgeController;
use App\Http\Controllers\Api\RobotApiController;
use App\Http\Middleware\AdminAuthMiddleware;

// 1. Cụm API Kiosk & Điều khiển Robot thời gian thực
Route::middleware('throttle:120,1')->group(function () {
    Route::get('robot/arbiter', [RobotApiController::class, 'arbiter']);
    Route::get('system_stats', [RobotApiController::class, 'systemStats']);
    Route::post('chat', [RobotApiController::class, 'chat']);
    Route::post('vision/chat', [RobotApiController::class, 'chat']);
    Route::match(['get', 'post'], 'tts', [RobotApiController::class, 'tts']);
});

// Nhóm API thay đổi trạng thái chuyển động / biểu cảm / an toàn của robot yêu cầu xác thực quản trị
Route::middleware([AdminAuthMiddleware::class, 'throttle:60,1'])->group(function () {
    Route::post('robot/arbiter', [RobotApiController::class, 'arbiter']);
    Route::post('robot/nav_goal', [RobotApiController::class, 'navGoal']);
    Route::post('robot/choreography', [RobotApiController::class, 'choreography']);
    Route::post('robot/expression', [RobotApiController::class, 'expression']);
    Route::post('robot/smart_mode', [RobotApiController::class, 'smartMode']);
});

// 2. Cụm API v1 Quản lý Tri thức, Đội Robot, Dashboard Live Snapshot & Đồng bộ Outbox v10.0
Route::prefix('v1')->group(function () {
    Route::middleware('throttle:120,1')->group(function () {
        Route::get('knowledge/search', [KnowledgeController::class, 'search']);
        Route::get('knowledge/export', [KnowledgeController::class, 'export']);
        Route::get('dashboard/snapshot', [RobotApiController::class, 'dashboardSnapshot']);
        Route::get('fleet', [RobotApiController::class, 'fleet']);
    });

    Route::middleware([AdminAuthMiddleware::class, 'throttle:120,1'])->group(function () {
        Route::post('turns', [KnowledgeController::class, 'storeTurn']);
        Route::post('sync', [KnowledgeController::class, 'receiveOutboxSync']);
        Route::post('knowledge', [KnowledgeController::class, 'apiStore']);
        Route::put('knowledge/{id}', [KnowledgeController::class, 'apiUpdate'])->whereNumber('id');
        Route::delete('knowledge/{id}', [KnowledgeController::class, 'apiDestroy'])->whereNumber('id');
    });
});
