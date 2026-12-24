<?php

namespace App\Http\Controllers;

use Illuminate\Support\Facades\Http;

class DashboardController extends Controller
{
    public function index()
    {
        try {
            $baseUrl = rtrim(config('services.fastapi.url'), '/');

            $deviceIds = [
                'MESIN-CUCI-01',
                'MAGIC-COM-02',
                'KIPAS-01',
                'LAMPU-01'
            ];

            // Periode pengumpulan data penelitian.
            $startDate = '2026-11-25T00:00:00+07:00';
            $endDate = '2026-11-28T00:00:00+07:00';

            // Mengambil seluruh data penelitian dari empat perangkat.
            $chartData = collect();

            foreach ($deviceIds as $deviceId) {
                $chartResponse = Http::timeout(20)->get(
                    $baseUrl . '/api/sensor-data',
                    [
                        'device_id' => $deviceId,
                        'start_date' => $startDate,
                        'end_date' => $endDate,
                        'limit' => 5000
                    ]
                );

                $chartResponse->throw();

                $deviceChartData = collect($chartResponse->json())
                    ->map(fn ($item) => (object) $item);

                $chartData = $chartData->merge($deviceChartData);
            }

            // Mengurutkan data berdasarkan waktu.
            $chartData = $chartData
                ->sortBy('recorded_at')
                ->values();

            // History Monitoring menggunakan data penelitian yang sama.
            $data = $chartData;

            // Mengambil data terbaru masing-masing perangkat
            // dalam periode penelitian untuk kartu dashboard.
            $devices = collect($deviceIds)->mapWithKeys(
                function ($deviceId) use (
                    $baseUrl,
                    $startDate,
                    $endDate
                ) {
                    $deviceResponse = Http::timeout(10)->get(
                        $baseUrl . '/api/sensor-data',
                        [
                            'device_id' => $deviceId,
                            'start_date' => $startDate,
                            'end_date' => $endDate,
                            'limit' => 1
                        ]
                    );

                    $deviceResponse->throw();

                    $item = collect($deviceResponse->json())->first();

                    return [
                        $deviceId => $item ? (object) $item : null
                    ];
                }
            );

            $latest = $data->last();
            $apiError = null;

        } catch (\Throwable $e) {
            $data = collect();
            $chartData = collect();
            $devices = collect();
            $latest = null;
            $apiError = 'Tidak dapat mengambil data dari FastAPI.';
        }

        return view('dashboard', compact(
            'data',
            'chartData',
            'devices',
            'latest',
            'apiError'
        ));
    }

public function predictEnergy()
{
    $deviceId = request()->query('device_id');
    $operatingCondition = request()->query('operating_condition');

    if (!$deviceId || !$operatingCondition) {
        return response()->json([
            'status' => 'error',
            'message' => 'Perangkat dan kondisi operasi harus dipilih.'
        ], 422);
    }

    try {
        $baseUrl = rtrim(config('services.fastapi.url'), '/');

        $response = Http::timeout(15)->get(
            $baseUrl . '/api/predict-energy',
            [
                'device_id' => $deviceId,
                'operating_condition' => $operatingCondition
            ]
        );

        return response()->json(
            $response->json(),
            $response->status()
        );

    } catch (\Throwable $e) {
        return response()->json([
            'status' => 'error',
            'message' => 'Tidak dapat terhubung ke layanan prediksi FastAPI.'
        ], 503);
    }
  }

    private function forwardV8($method, $endpoint, $payload = [])
    {
        try {
            $baseUrl = rtrim(config('services.fastapi.url'), '/');

            $client = Http::timeout(15)->acceptJson();

            $response = $method === 'POST'
                ? $client->post($baseUrl . $endpoint, $payload)
                : $client->get($baseUrl . $endpoint, $payload);

            return response()->json(
                $response->json(),
                $response->status()
            )->header('Cache-Control', 'no-store');

        } catch (\Throwable $e) {
            return response()->json([
                'status' => 'error',
                'message' => 'Layanan FastAPI V8 tidak dapat dihubungi.'
            ], 503);
        }
    }

    public function predictEnergyV8()
    {
        $data = request()->validate([
            'device_id' => 'required|string|max:50'
        ]);

        return $this->forwardV8(
            'GET',
            '/api/predict-energy-v8',
            $data
        );
    }

    public function activeSessionV8()
    {
        $data = request()->validate([
            'device_id' => 'required|string|max:50'
        ]);

        return $this->forwardV8(
            'GET',
            '/api/v8/sessions/active',
            $data
        );
    }

    public function startSessionV8()
    {
        $data = request()->validate([
            'device_id' => 'required|string|max:50',
            'operating_condition' => 'required|string|max:50'
        ]);

        return $this->forwardV8(
            'POST',
            '/api/v8/sessions/start',
            $data
        );
    }

    public function closeSessionV8($sessionId)
    {
        if (!ctype_digit((string) $sessionId)) {
            return response()->json([
                'message' => 'ID sesi tidak valid.'
            ], 422);
        }

        return $this->forwardV8(
            'POST',
            '/api/v8/sessions/' . $sessionId . '/close'
        );
    }
}
