// Function create chart
function createSensorChart(canvasId, label, color) {
	const ctx = document.getElementById(canvasId).getContext("2d");
	return new Chart(ctx, {
		type: "line",
		data: {
			labels: [],
			datasets: [
				{
					label: label,
					data: [],
					borderColor: color,
					backgroundColor: color + "30",
					fill: true,
					tension: 0.2,
					pointRadius: 2,
				},
			],
		},
		options: {
			scales: { y: { beginAtZero: false } },
			plugins: { legend: { display: false } },
		},
	});
}

const co2Chart = createSensorChart("co2Chart", "CO₂ (ppm)", "#6f42c1");
const tempChart = createSensorChart("tempChart", "Temperature (°C)", "#fd7e14");
const humidityChart = createSensorChart(
	"humidityChart",
	"Humidity (%)",
	"#0d6efd"
);
const particle1Chart = createSensorChart(
	"pm1Chart",
	"Particle (PM1.0)",
	"#198754"
);
const particle2_5Chart = createSensorChart(
	"pm25Chart",
	"Particle (PM2.5)",
	"#ff00ff"
);
const particle10Chart = createSensorChart(
	"pm10Chart",
	"Particle (PM10.0)",
	"#ff0000"
);

async function updateDashboard() {
    try {
        const response = await fetch('/get_latest_data');
        const dataHistory = await response.json();

        if (dataHistory.length === 0) return;

        const labels = dataHistory.map(d => d.timestamp);
        const co2Data = dataHistory.map(d => d.co2_ppm);
        const tempData = dataHistory.map(d => d.temperature_c);
        const humidityData = dataHistory.map(d => d.humidity_percent);
        const pm1Data = dataHistory.map(d => d.pm1_0_ug_m3);
        const pm25Data = dataHistory.map(d => d.pm2_5_ug_m3);
        const pm10Data = dataHistory.map(d => d.pm10_0_ug_m3);

        function updateChart(chart, chartLabels, chartData) {
            chart.data.labels = chartLabels;
            chart.data.datasets[0].data = chartData;
            chart.update();
        }

        updateChart(co2Chart, labels, co2Data);
        updateChart(tempChart, labels, tempData);
        updateChart(humidityChart, labels, humidityData);
        updateChart(particle1Chart, labels, pm1Data);
        updateChart(particle2_5Chart, labels, pm25Data);
        updateChart(particle10Chart, labels, pm10Data);
    } catch (error) {
        console.error("Error updating dashboard :", error);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    updateDashboard();
    setInterval(updateDashboard, 15000);
});