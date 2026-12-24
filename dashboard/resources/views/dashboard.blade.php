
<!DOCTYPE html>
<html lang="id">
<head>
    <title>Smart Energy Monitoring</title>
    <link rel="icon" href="{{ asset('logo-listrik.svg') }}" type="image/svg+xml">

    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

    <style>
        body {
            background: #f5f7fa;
        }

        .card-box {
            border: none;
            border-radius: 15px;
            box-shadow: 0 4px 10px rgba(0,0,0,0.08);
        }

        .title {
            font-size: 14px;
            color: gray;
        }

        .value {
            font-size: 25px;
            font-weight: bold;
            overflow-wrap: anywhere;
        }

        .brand-header {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .brand-logo {
            width: 48px;
            height: 48px;
            object-fit: contain;
        }

        .brand-spinner {
            display: none;
            width: 36px;
            height: 36px;
            border: 4px solid #f8c9a8;
            border-top-color: #f47721;
            border-radius: 50%;
            animation: brand-spin 0.8s linear infinite;
        }

        .brand-header.is-loading .brand-logo {
            display: none;
        }

        .brand-header.is-loading .brand-spinner {
            display: inline-block;
        }

        @keyframes brand-spin {
            to { transform: rotate(360deg); }
        }
	.chart-container {
    position: relative;
    width: 100%;
    height: 320px;
}

@media (max-width: 768px) {
    .chart-container {
        height: 280px;
    }
}
    </style>
</head>

<body>

<div class="container mt-5 mb-5">

    @if($apiError)
        <div class="alert alert-danger">
            {{ $apiError }}
        </div>
    @endif

    <header class="brand-header is-loading mb-4" aria-busy="true">
        <span class="brand-spinner" role="status" aria-label="Loading"></span>
        <img class="brand-logo" src="{{ asset('logo-listrik.svg') }}" alt="Logo Listrik">
        <div>
            <h2 class="mb-0">Smart Energy Monitoring Dashboard</h2>
            <small class="text-muted">Monitoring Empat Perangkat Listrik</small>
        </div>
    </header>
<div class="card card-box p-4 mb-4">
    <h4>Power Monitoring Chart</h4>

<div class="row mb-3">
    <div class="col-md-4 mb-2">
        <div class="card card-box p-3">
            <div class="title">Jumlah Data Grafik</div>
            <div class="value" id="chartDataCount">0</div>
            <small class="text-muted">Sampel pembacaan</small>
        </div>
    </div>

    <div class="col-md-8 mb-2">
        <div class="card card-box p-3">
            <div class="title">Rentang Waktu Data</div>
            <div class="fw-bold" id="chartTimeRange">-</div>
        </div>
    </div>
</div>

<div class="row mb-3">
    <div class="col-md-6 mb-2">
        <label for="deviceFilter" class="form-label">
            Pilih Perangkat
        </label>

        <select id="deviceFilter" class="form-select">
            <option value="ALL">Semua Perangkat</option>
            <option value="MESIN-CUCI-01">MESIN-CUCI-01</option>
            <option value="MAGIC-COM-02">MAGIC-COM-02</option>
            <option value="KIPAS-01">KIPAS-01</option>
            <option value="LAMPU-01">LAMPU-01</option>
        </select>
    </div>

    <div class="col-md-6 mb-2">
        <label for="dateFilter" class="form-label">
            Pilih Hari Pengumpulan
        </label>

        <select id="dateFilter" class="form-select">
            <option value="ALL">Semua Tanggal</option>
            <option value="2026-11-25">Hari ke-1 (25 November 2026)</option>
            <option value="2026-11-26">Hari ke-2 (26 November 2026)</option>
            <option value="2026-11-27">Hari ke-3 (27 November 2026)</option>
        </select>
    </div>
</div>

    <div class="chart-container">
    <canvas id="powerChart"></canvas>
    </div>
</div>


    <h4 class="mb-3">Ringkasan Perangkat</h4>

    <div class="row mb-4">

        @foreach($devices as $deviceId => $device)
        <div class="col-md-6 col-xl-3 mb-3">
            <div class="card card-box p-3 h-100">

                <h5 class="fw-bold mb-3">{{ $deviceId }}</h5>

                <div class="title">Voltage</div>
                <div class="value">
                    {{ $device && $device->voltage !== null ? number_format((float) $device->voltage, 2) : '-' }} V
                </div>

                <hr>

                <div class="title">Current</div>
                <div class="value">
                    {{ $device && $device->current !== null ? number_format((float) $device->current, 3) : '-' }} A
                </div>

                <hr>

                <div class="title">Power</div>
                <div class="value">
                    {{ $device && $device->power !== null ? number_format((float) $device->power, 2) : '-' }} W
                </div>

                <hr>

                <div class="title">Energy</div>
                <div class="value">
                    {{ $device && $device->energy !== null ? number_format((float) $device->energy, 3) : '-' }} kWh
                </div>

                <hr>

                <div class="title">Last Recorded</div>
                <small>
                    {{ $device ? $device->recorded_at : 'Belum ada data' }}
                </small>

            </div>
        </div>
        @endforeach

    </div>




<!-- V8 Energy Prediction -->
<div class="card card-box p-4 mb-4">

    <h4>Prediksi Konsumsi Energi</h4>

    <p class="text-muted">
        Prediksi konsumsi energi listrik untuk 10 detik
        berikutnya menggunakan model V8 dengan metode
        Random Forest dan Baseline Power.
    </p>

    <input type="hidden" id="v8CsrfToken"
        value="{{ csrf_token() }}">

    <div class="row align-items-end">

        <div class="col-md-6 mb-3">
            <label for="predictionDevice" class="form-label">
                Pilih Perangkat
            </label>

            <select id="predictionDevice" class="form-control">
                <option value="">-- Pilih Perangkat --</option>
                <option value="MESIN-CUCI-01">Mesin Cuci</option>
                <option value="MAGIC-COM-02">Magic Com</option>
                <option value="KIPAS-01">Kipas Angin</option>
                <option value="LAMPU-01">Lampu</option>
            </select>
        </div>

        <div class="col-md-6 mb-3">
            <label for="predictionCondition" class="form-label">
                Kondisi Operasi
            </label>

            <select id="predictionCondition"
                class="form-control" disabled>
                <option value="">-- Pilih Kondisi --</option>
            </select>
        </div>

    </div>

    <div class="border rounded p-3 mb-3">
        <div class="title">Status Sesi Operasi</div>

        <div id="v8SessionStatus" class="fw-bold">
            Belum memilih perangkat
        </div>

        <small id="v8SessionInfo" class="text-muted">
            Pilih perangkat untuk memeriksa sesi operasi.
        </small>
    </div>

    <div class="row">

        <div class="col-md-4 mb-2">
            <button type="button"
                id="startSessionButton"
                class="btn btn-success w-100" disabled>
                Mulai Sesi
            </button>
        </div>

        <div class="col-md-4 mb-2">
            <button type="button"
                id="closeSessionButton"
                class="btn btn-outline-danger w-100" disabled>
                Akhiri Sesi
            </button>
        </div>

        <div class="col-md-4 mb-2">
            <button type="button"
                id="predictEnergyButton"
                class="btn btn-primary w-100" disabled>
                Prediksi Energi
            </button>
        </div>

    </div>

    <div id="predictionResult"
        class="mt-3" style="display: none;">

        <hr>

        <h5>Hasil Prediksi Energi V8</h5>

        <div class="row mb-3">

            <div class="col-md-6 mb-3">
                <div class="title">Perangkat</div>
                <div class="value" id="predictionDeviceResult">-</div>
            </div>

            <div class="col-md-6 mb-3">
                <div class="title">Kondisi Operasi</div>
                <div class="value" id="predictionConditionResult">-</div>
            </div>

            <div class="col-md-6 mb-3">
                <div class="title">Prediksi Energi (Wh)</div>
                <div class="value" id="predictionWh">-</div>
            </div>

            <div class="col-md-6 mb-3">
                <div class="title">Prediksi Energi (kWh)</div>
                <div class="value" id="predictionKwh">-</div>
            </div>

            <div class="col-md-6 mb-3">
                <div class="title">Metode Prediksi</div>
                <div class="value" id="predictionMethod">-</div>
            </div>

            <div class="col-md-6 mb-3">
                <div class="title">Horizon Prediksi</div>
                <div class="value" id="predictionHorizon">-</div>
            </div>

            <div class="col-md-6 mb-3">
                <div class="title">Awal Interval Prediksi</div>
                <small id="predictionForecastStart">-</small>
            </div>

            <div class="col-md-6 mb-3">
                <div class="title">Akhir Interval Prediksi</div>
                <small id="predictionForecastEnd">-</small>
            </div>

            <div class="col-md-12 mb-2">
                <div class="title">Keterangan Metode</div>
                <small id="predictionRoutingReason">-</small>
            </div>

        </div>

    </div>

    <div id="predictionMessage"
        class="mt-3" role="alert"></div>

</div>
<!-- End V8 Energy Prediction -->




    <div class="card card-box p-4">
        <h4 id="historyTitle">History Monitoring - Semua Perangkat</h4>
	<p class="text-muted mb-2" id="historyDataCount">
    		Menampilkan 0 data
	</p>

        <div class="table-responsive">
            <table class="table table-striped table-hover mt-3">

                <thead>
                    <tr>
                        <th>Voltage</th>
                        <th>Current</th>
                        <th>Power</th>
                        <th>Energy</th>
                        <th>Device</th>
                        <th>Recorded At</th>
                    </tr>
                </thead>

                <tbody id="historyTableBody">
                    @forelse($data as $item)
                    <tr>
                        <td>{{ $item->voltage }}</td>
                        <td>{{ $item->current }}</td>
                        <td>{{ $item->power }}</td>
                        <td>{{ $item->energy }}</td>
                        <td>{{ $item->device_id }}</td>
                        <td>{{ $item->recorded_at }}</td>
                    </tr>
                    @empty
                    <tr>
                        <td colspan="6" class="text-center">Belum ada data.</td>
                    </tr>
                    @endforelse
                </tbody>
            </table>
        </div>

        <!-- Pagination History Monitoring -->
        <div class="d-flex justify-content-between align-items-center mt-3 flex-wrap gap-2">
            <small id="historyPageInfo" class="text-muted">
                Halaman 1 dari 1
            </small>

            <div>
                <button
                    type="button"
                    id="historyPrev"
                    class="btn btn-outline-primary btn-sm"
                    disabled>
                    Sebelumnya
                </button>

                <button
                    type="button"
                    id="historyNext"
                    class="btn btn-outline-primary btn-sm"
                    disabled>
                    Berikutnya
                </button>
            </div>
        </div>
    </div>
</div>

<script>
    window.addEventListener('load', function () {
        const header = document.querySelector('.brand-header');
        header.classList.remove('is-loading');
        header.setAttribute('aria-busy', 'false');
    });


const monitoringData = [
    @foreach($chartData as $item)
    {
        device: @json($item->device_id),
        time: @json($item->recorded_at),
        power: {{ $item->power ?? 0 }}
    },
    @endforeach
];

const ctx = document.getElementById('powerChart');

const powerChart = new Chart(ctx, {
    type: 'line',
    data: {
        labels: [],
        datasets: [{
            label: 'Power Consumption (Watt)',
            data: [],
            borderWidth: 2,
            tension: 0.2
        }]
    },
    options: {
        responsive: true,
	maintainAspectRatio: false,
        scales: {
            x: {
                ticks: {
                    maxTicksLimit: 10
                }
            },
            y: {
                beginAtZero: true,
                title: {
                    display: true,
                    text: 'Power (Watt)'
                }
            }
        }
    }
});

// Pengaturan pagination History Monitoring
const historyPageSize = 50;
let historyCurrentPage = 1;

function updateDashboard() {
const selectedDevice = document.getElementById('deviceFilter').value;
const selectedDate = document.getElementById('dateFilter').value;

function matchesDateRange(item) {
    if (selectedDate === 'ALL') {
        return true;
    }

    const itemDate = String(item.time).slice(0, 10);

    return itemDate === selectedDate;
}

    // Filter grafik
    
    const filteredData = monitoringData.filter(item => {
        const matchesDevice =
            selectedDevice === 'ALL' || item.device === selectedDevice;

        return matchesDevice && matchesDateRange(item);
    });

    powerChart.data.labels = filteredData.map(item => item.time);
    powerChart.data.datasets[0].data = filteredData.map(item => item.power);

    powerChart.data.datasets[0].label =
        selectedDevice === 'ALL'
        ? 'Power Consumption - Semua Perangkat (Watt)'
        : 'Power Consumption - ' + selectedDevice + ' (Watt)';

    powerChart.update();


    // Memperbarui jumlah data grafik.
    document.getElementById('chartDataCount').textContent =
        filteredData.length.toLocaleString('id-ID');

    // Memperbarui rentang waktu grafik.
    
    // Memperbarui rentang waktu grafik.
    const chartTimeRange = document.getElementById('chartTimeRange');

    const dateLabels = {
        'ALL': 'Semua Tanggal',
        '2026-11-25': 'Hari ke-1 (25 November 2026)',
        '2026-11-26': 'Hari ke-2 (26 November 2026)',
        '2026-11-27': 'Hari ke-3 (27 November 2026)'
    };

    const selectedDateLabel = dateLabels[selectedDate];

    if (filteredData.length > 0) {
        const sortedTimes = filteredData
            .map(item => new Date(item.time))
            .filter(date => !isNaN(date.getTime()))
            .sort((a, b) => a - b);

        if (sortedTimes.length > 0) {
            const formatDate = date => date.toLocaleString('id-ID', {
                day: '2-digit',
                month: 'short',
                year: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
            });

            chartTimeRange.textContent =
                formatDate(sortedTimes[0]) + ' sampai ' +
                formatDate(sortedTimes[sortedTimes.length - 1]) +
                ' | ' + selectedDateLabel;
        } else {
            chartTimeRange.textContent = 'Belum ada data';
        }
    } else {
        chartTimeRange.textContent = 'Belum ada data';
    }

    // Filter tabel History Monitoring
    const historyData = [
    @foreach($chartData as $item)
    {
        device: @json($item->device_id),
        voltage: @json($item->voltage),
        current: @json($item->current),
        power: @json($item->power),
        energy: @json($item->energy),
        time: @json($item->recorded_at)
    },
    @endforeach
];

    
    const filteredHistory = historyData.filter(item => {
        const matchesDevice =
            selectedDevice === 'ALL' || item.device === selectedDevice;

        return matchesDevice && matchesDateRange(item);
    });


    
    const tableBody = document.getElementById('historyTableBody');
    const historyTitle = document.getElementById('historyTitle');
    const historyPageInfo = document.getElementById('historyPageInfo');
    const historyPrev = document.getElementById('historyPrev');
    const historyNext = document.getElementById('historyNext');

    historyTitle.textContent =
        selectedDevice === 'ALL'
        ? 'History Monitoring - Semua Perangkat'
        : 'History Monitoring - ' + selectedDevice;

    // Menghitung jumlah halaman berdasarkan hasil filter.
    const totalPages = Math.max(
        1,
        Math.ceil(filteredHistory.length / historyPageSize)
    );

    // Memastikan halaman aktif tidak melebihi jumlah halaman.
    historyCurrentPage = Math.min(historyCurrentPage, totalPages);

    const startIndex = (historyCurrentPage - 1) * historyPageSize;

    const paginatedHistory = filteredHistory.slice(
        startIndex,
        startIndex + historyPageSize
    );

    // Menampilkan jumlah data dan rentang baris.
    if (filteredHistory.length === 0) {
        document.getElementById('historyDataCount').textContent =
            'Total 0 data';

        tableBody.innerHTML =
            '<tr><td colspan="6" class="text-center">Belum ada data untuk filter ini.</td></tr>';
    } else {
        const firstRow = startIndex + 1;
        const lastRow = startIndex + paginatedHistory.length;

        document.getElementById('historyDataCount').textContent =
            'Menampilkan ' +
            firstRow.toLocaleString('id-ID') +
            '-' +
            lastRow.toLocaleString('id-ID') +
            ' dari ' +
            filteredHistory.length.toLocaleString('id-ID') +
            ' data';

        tableBody.innerHTML = paginatedHistory.map(item => `
            <tr>
                <td>${item.voltage ?? '-'}</td>
                <td>${item.current ?? '-'}</td>
                <td>${item.power ?? '-'}</td>
                <td>${item.energy ?? '-'}</td>
                <td>${item.device}</td>
                <td>${item.time ?? '-'}</td>
            </tr>
        `).join('');
    }

    // Memperbarui informasi dan status tombol pagination.
    historyPageInfo.textContent =
        'Halaman ' +
        historyCurrentPage.toLocaleString('id-ID') +
        ' dari ' +
        totalPages.toLocaleString('id-ID');

    historyPrev.disabled = historyCurrentPage === 1;
    historyNext.disabled = historyCurrentPage >= totalPages;
}

document.getElementById('deviceFilter').addEventListener('change', function () {
    historyCurrentPage = 1;
    updateDashboard();
});

// V8 Session and Energy Prediction

const predictionDevice = document.getElementById('predictionDevice');
const predictionCondition = document.getElementById('predictionCondition');

const startSessionButton = document.getElementById('startSessionButton');
const closeSessionButton = document.getElementById('closeSessionButton');
const predictEnergyButton = document.getElementById('predictEnergyButton');

const predictionResult = document.getElementById('predictionResult');
const predictionMessage = document.getElementById('predictionMessage');

const v8SessionStatus = document.getElementById('v8SessionStatus');
const v8SessionInfo = document.getElementById('v8SessionInfo');

const predictionConditions = {
    'MESIN-CUCI-01': [
        { value: 'WASH', label: 'Wash (Mencuci)' },
        { value: 'JEDA_BILAS_MANUAL', label: 'Jeda Bilas Manual' },
        { value: 'SPIN', label: 'Spin (Pengeringan)' }
    ],
    'MAGIC-COM-02': [
        { value: 'COOK', label: 'Cook (Memasak)' },
        { value: 'WARM', label: 'Warm (Menghangatkan)' }
    ],
    'KIPAS-01': [
        { value: 'SPEED_1', label: 'Kecepatan 1' },
        { value: 'SPEED_2', label: 'Kecepatan 2' },
        { value: 'SPEED_3', label: 'Kecepatan 3' }
    ],
    'LAMPU-01': [
        { value: 'ON', label: 'Menyala' }
    ]
};

let activeV8Session = null;
let v8Busy = false;
let v8SessionChecked = false;

function showV8Message(message, type = 'warning') {
    predictionMessage.className = 'mt-3 alert alert-' + type;
    predictionMessage.textContent = message;
}

function clearV8Result() {
    predictionResult.style.display = 'none';
    predictionMessage.className = 'mt-3';
    predictionMessage.textContent = '';
}

function formatV8Time(value) {
    if (!value) return '-';

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return '-';

    return date.toLocaleString('id-ID', {
        timeZone: 'Asia/Jakarta',
        dateStyle: 'medium',
        timeStyle: 'medium'
    }) + ' WIB';
}

function updateV8Buttons() {
    predictionDevice.disabled = v8Busy;

    predictionCondition.disabled =
        v8Busy ||
        !predictionDevice.value ||
        !v8SessionChecked ||
        Boolean(activeV8Session);

    startSessionButton.disabled =
        v8Busy ||
        !v8SessionChecked ||
        !predictionDevice.value ||
        !predictionCondition.value ||
        Boolean(activeV8Session);

    closeSessionButton.disabled =
        v8Busy || !activeV8Session;

    predictEnergyButton.disabled =
        v8Busy || !activeV8Session;
}

function setV8Busy(value) {
    v8Busy = value;
    updateV8Buttons();
}

async function requestV8(url, method = 'GET', payload = null) {
    const options = {
        method: method,
        cache: 'no-store',
        credentials: 'same-origin',
        headers: {
            'Accept': 'application/json',
            'X-CSRF-TOKEN':
                document.getElementById('v8CsrfToken').value
        }
    };

    if (method === 'POST') {
        options.headers['Content-Type'] = 'application/json';
        options.body = JSON.stringify(payload || {});
    }

    const response = await fetch(url, options);

    let data;

    try {
        data = await response.json();
    } catch {
        throw new Error('Respons server bukan JSON yang valid.');
    }

    if (!response.ok) {
        let message = 'Permintaan gagal (HTTP ' + response.status + ').';

        if (typeof data.detail === 'string') {
            message = data.detail;
        } else if (data.detail && data.detail.message) {
            message = data.detail.message;
        } else if (data.message) {
            message = data.message;
        }

        throw new Error(message);
    }

    return data;
}

function populateV8Conditions(deviceId) {
    predictionCondition.innerHTML =
        '<option value="">-- Pilih Kondisi --</option>';

    (predictionConditions[deviceId] || []).forEach(condition => {
        const option = document.createElement('option');
        option.value = condition.value;
        option.textContent = condition.label;
        predictionCondition.appendChild(option);
    });
}

async function refreshV8Session() {
    activeV8Session = null;
    v8SessionChecked = false;

    const deviceId = predictionDevice.value;

    if (!deviceId) {
        v8SessionStatus.textContent = 'Belum memilih perangkat';
        v8SessionInfo.textContent = 'Pilih perangkat terlebih dahulu.';
        updateV8Buttons();
        return;
    }

    v8SessionStatus.textContent = 'Memeriksa sesi...';
    v8SessionInfo.textContent = '';

    try {
        const data = await requestV8(
            '/dashboard/v8/sessions/active?device_id=' +
            encodeURIComponent(deviceId)
        );

        if (data.active === true && data.session &&
            data.session.device_id === deviceId) {

            activeV8Session = data.session;

            predictionCondition.value =
                activeV8Session.operating_condition;

            v8SessionStatus.textContent = 'Sesi Aktif';

            v8SessionInfo.textContent =
                'ID sesi: ' + activeV8Session.session_id +
                ' | Kondisi: ' + activeV8Session.operating_condition +
                ' | Mulai: ' + formatV8Time(activeV8Session.started_at);

        } else if (data.active === false) {
            v8SessionStatus.textContent = 'Belum Ada Sesi Aktif';
            v8SessionInfo.textContent =
                'Pilih kondisi operasi dan mulai sesi saat perangkat beroperasi.';
        } else {
            throw new Error('Respons status sesi tidak valid.');
        }

        v8SessionChecked = true;

    } catch (error) {
        v8SessionStatus.textContent = 'Status Sesi Tidak Diketahui';
        v8SessionInfo.textContent = error.message;
        throw error;

    } finally {
        updateV8Buttons();
    }
}

predictionDevice.addEventListener('change', async function () {
    clearV8Result();
    populateV8Conditions(this.value);
    setV8Busy(true);

    try {
        await refreshV8Session();
    } catch (error) {
        showV8Message(error.message);
    } finally {
        setV8Busy(false);
    }
});

predictionCondition.addEventListener('change', function () {
    clearV8Result();
    updateV8Buttons();
});

startSessionButton.addEventListener('click', async function () {
    if (v8Busy || !v8SessionChecked || activeV8Session ||
        !predictionDevice.value || !predictionCondition.value) return;

    if (!window.confirm(
        'Pastikan perangkat benar-benar beroperasi pada kondisi yang dipilih. Mulai sesi?'
    )) return;

    clearV8Result();
    setV8Busy(true);

    try {
        await requestV8('/dashboard/v8/sessions/start', 'POST', {
            device_id: predictionDevice.value,
            operating_condition: predictionCondition.value
        });

        await refreshV8Session();

        showV8Message(
            'Sesi berhasil dimulai. Tunggu pembacaan sensor terbaru.',
            'success'
        );

    } catch (error) {
        const message = error.message;
        try { await refreshV8Session(); } catch {}
        showV8Message(message);

    } finally {
        setV8Busy(false);
    }
});

closeSessionButton.addEventListener('click', async function () {
    if (v8Busy || !activeV8Session) return;

    if (!window.confirm('Akhiri sesi operasi yang sedang aktif?')) return;

    clearV8Result();
    setV8Busy(true);

    try {
        await requestV8(
            '/dashboard/v8/sessions/' +
            encodeURIComponent(activeV8Session.session_id) +
            '/close',
            'POST'
        );

        await refreshV8Session();

        showV8Message('Sesi operasi berhasil diakhiri.', 'success');

    } catch (error) {
        const message = error.message;
        try { await refreshV8Session(); } catch {}
        showV8Message(message);

    } finally {
        setV8Busy(false);
    }
});

predictEnergyButton.addEventListener('click', async function () {
    if (v8Busy || !activeV8Session) return;

    clearV8Result();
    setV8Busy(true);

    predictEnergyButton.textContent = 'Memproses Prediksi...';

    try {
        const data = await requestV8(
            '/dashboard/predict-energy-v8?device_id=' +
            encodeURIComponent(predictionDevice.value)
        );

        if (
            data.status !== 'success' ||
            data.model_version !== 'V8' ||
            data.device_id !== predictionDevice.value ||
            String(data.session_id) !== String(activeV8Session.session_id) ||
            data.operating_condition !== activeV8Session.operating_condition ||
            data.horizon_seconds !== 10 ||
            !Number.isFinite(data.predicted_energy_wh) ||
            !Number.isFinite(data.predicted_energy_kwh) ||
            !['RF_FULL_LAG', 'BASELINE_POWER'].includes(data.prediction_method)
        ) {
            throw new Error('Respons prediksi V8 tidak valid atau sesi berubah.');
        }

        document.getElementById('predictionDeviceResult').textContent =
            data.device_id;

        document.getElementById('predictionConditionResult').textContent =
            data.operating_condition;

        document.getElementById('predictionWh').textContent =
            data.predicted_energy_wh.toLocaleString('id-ID', {
                minimumFractionDigits: 6,
                maximumFractionDigits: 6
            }) + ' Wh';

        document.getElementById('predictionKwh').textContent =
            data.predicted_energy_kwh.toLocaleString('id-ID', {
                minimumFractionDigits: 9,
                maximumFractionDigits: 9
            }) + ' kWh';

        document.getElementById('predictionMethod').textContent =
            data.prediction_method;

        document.getElementById('predictionHorizon').textContent =
            data.horizon_seconds + ' detik';

        document.getElementById('predictionForecastStart').textContent =
            formatV8Time(data.forecast_start);

        document.getElementById('predictionForecastEnd').textContent =
            formatV8Time(data.forecast_end);

        const reasons = {
            RF_ROUTE: 'Random Forest dengan fitur lag yang valid.',
            KNOWN_BASELINE_ROUTE: 'Baseline Power sesuai kondisi operasi.',
            WARMUP_HISTORY: 'Baseline sementara: riwayat belum mencukupi.',
            HISTORY_GAP_TOO_LARGE: 'Baseline: interval riwayat terlalu panjang.',
            SESSION_OR_CONDITION_CHANGED: 'Baseline: riwayat sesi tidak sesuai.',
            INVALID_RF_FEATURES: 'Baseline: fitur riwayat tidak valid.'
        };

        document.getElementById('predictionRoutingReason').textContent =
            reasons[data.routing_reason] || data.routing_reason || '-';

        predictionResult.style.display = 'block';

        showV8Message(
            'Prediksi V8 berhasil dihitung untuk interval waktu yang ditampilkan.',
            'success'
        );

    } catch (error) {
        const message = error.message;
        try { await refreshV8Session(); } catch {}
        showV8Message(message);

    } finally {
        predictEnergyButton.textContent = 'Prediksi Energi';
        setV8Busy(false);
    }
});

updateV8Buttons();

// End V8 Session and Energy Prediction

document.getElementById('dateFilter').addEventListener('change', function () {
    historyCurrentPage = 1;
    updateDashboard();
});

// Tombol halaman sebelumnya.
document.getElementById('historyPrev').addEventListener('click', function () {
    if (historyCurrentPage > 1) {
        historyCurrentPage--;
        updateDashboard();
    }
});

// Tombol halaman berikutnya.
document.getElementById('historyNext').addEventListener('click', function () {
    historyCurrentPage++;
    updateDashboard();
});

updateDashboard();

</script>

</body>
</html>
