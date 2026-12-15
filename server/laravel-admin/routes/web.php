<?php

use Illuminate\Support\Facades\Route;
use App\Http\Controllers\DashboardController;
use App\Http\Middleware\AdminAuthMiddleware;

// Trang Dashboard theo dõi trạng thái chung (LUMI Admin OS v10.0)
Route::get('/', [DashboardController::class, 'index'])->name('dashboard');

// API nội bộ phục vụ tự làm mới AJAX không tải lại trang & kiểm tra Trạm biên (:8085)
Route::middleware('throttle:120,1')->group(function () {
    Route::get('/dashboard/snapshot', [DashboardController::class, 'snapshot'])->name('dashboard.snapshot');
    Route::get('/dashboard/edge-status', [DashboardController::class, 'edgeStatus'])->name('dashboard.edge_status');
});

// Nhóm lệnh điều khiển robot & quản trị kho tri thức được bảo vệ bởi xác thực quản trị + CSRF + rate limit
Route::middleware([AdminAuthMiddleware::class, 'throttle:45,1'])->group(function () {
    // Điều khiển Robot 3D / Hội thoại / An toàn qua MQTT
    Route::post('/cmd/{robotId}/mode', [DashboardController::class, 'changeMode'])
        ->where('robotId', '[A-Za-z0-9_-]+')
        ->name('robot.cmd.mode');
    Route::post('/cmd/{robotId}/say', [DashboardController::class, 'sayPhrase'])
        ->where('robotId', '[A-Za-z0-9_-]+')
        ->name('robot.cmd.say');
    Route::post('/cmd/{robotId}/expression', [DashboardController::class, 'setExpression'])
        ->where('robotId', '[A-Za-z0-9_-]+')
        ->name('robot.cmd.expression');
    Route::post('/cmd/{robotId}/smart-mode', [DashboardController::class, 'setSmartMode'])
        ->where('robotId', '[A-Za-z0-9_-]+')
        ->name('robot.cmd.smart_mode');
    Route::post('/cmd/{robotId}/nav-goal', [DashboardController::class, 'sendNavGoal'])
        ->where('robotId', '[A-Za-z0-9_-]+')
        ->name('robot.cmd.nav_goal');
    Route::post('/cmd/{robotId}/estop', [DashboardController::class, 'emergencyStop'])
        ->where('robotId', '[A-Za-z0-9_-]+')
        ->name('robot.cmd.estop');
    Route::post('/cmd/{robotId}/estop/release', [DashboardController::class, 'releaseEstop'])
        ->where('robotId', '[A-Za-z0-9_-]+')
        ->name('robot.cmd.estop.release');

    // Quản trị Kho tri thức HPC đầy đủ CRUD + Xuất CSV chuẩn kb_seed.csv
    Route::post('/knowledge', [DashboardController::class, 'storeKnowledge'])->name('knowledge.store');
    Route::put('/knowledge/{id}', [DashboardController::class, 'updateKnowledge'])
        ->whereNumber('id')
        ->name('knowledge.update');
    Route::post('/knowledge/{id}/toggle', [DashboardController::class, 'toggleKnowledge'])
        ->whereNumber('id')
        ->name('knowledge.toggle');
    Route::delete('/knowledge/{id}', [DashboardController::class, 'destroyKnowledge'])
        ->whereNumber('id')
        ->name('knowledge.destroy');
    Route::get('/knowledge/export-csv', [DashboardController::class, 'exportKnowledgeCsv'])
        ->name('knowledge.export.csv');
});
