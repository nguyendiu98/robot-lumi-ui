<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Telemetry extends Model
{
    protected $table = 'telemetry';
    public $timestamps = false;

    protected $fillable = [
        'robot_id',
        'cpu_temp_c',
        'cpu_pct',
        'ram_pct',
        'wifi_dbm',
        'uptime_s',
        'created_at',
    ];

    protected $casts = [
        'created_at' => 'datetime',
    ];
}
