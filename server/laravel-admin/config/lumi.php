<?php

return [
    'version' => '10.0.0',
    'robot_id' => env('ROBOT_ID', 'lumi-01'),
    'admin_api_key' => env('ADMIN_API_KEY', 'lumi_admin_secret_2026'),
    'edge_url' => rtrim((string) env('EDGE_URL', 'http://127.0.0.1:8085'), '/'),
    'mqtt' => [
        'host' => env('MQTT_HOST', '127.0.0.1'),
        'port' => (int) env('MQTT_PORT', 1883),
        'user' => env('MQTT_USER', 'laravel'),
        'password' => env('MQTT_PASSWORD', 'laravel_admin_secret_2026'),
        'client_id' => env('MQTT_CLIENT_ID', 'laravel-admin'),
    ],
];
