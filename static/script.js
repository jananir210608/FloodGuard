
"use strict";

// ==========================================
// FLOODGUARD - MAIN APPLICATION
// ==========================================

const locations = {
    Chennai: [13.0827, 80.2707],
    Tambaram: [12.9249, 80.1000],
    Avadi: [13.1147, 80.1098],
    Velachery: [12.9750, 80.2210]
};

let floodMap = null;
let rainChart = null;

// ==========================================
// API HELPER
// ==========================================

async function fetchJSON(url, options = {}) {
    const response = await fetch(url, options);

    let data = {};

    try {
        data = await response.json();
    } catch (error) {
        console.error("Invalid server response:", error);
    }

    if (!response.ok) {
        throw new Error(
            data.message ||
            data.error ||
            `Request failed: ${response.status}`
        );
    }

    return data;
}

// ==========================================
// WEATHER MONITORING AGENT
// ==========================================

async function loadWeather(location) {
    try {
        const data = await fetchJSON(
            `/api/weather/${encodeURIComponent(location)}`
        );

        const elements = {
            temperature: document.getElementById("temperature"),
            humidity: document.getElementById("humidity"),
            rainfall: document.getElementById("rainfall"),
            wind: document.getElementById("wind"),
            status: document.getElementById("weather-status"),
            time: document.getElementById("weather-time")
        };

        if (elements.temperature) {
            elements.temperature.textContent =
                `${data.temperature} °C`;
        }

        if (elements.humidity) {
            elements.humidity.textContent =
                `${data.humidity}%`;
        }

        if (elements.rainfall) {
            elements.rainfall.textContent =
                `${data.rainfall} mm`;
        }

        if (elements.wind) {
            elements.wind.textContent =
                `${data.wind_speed} km/h`;
        }

        if (elements.status) {
            elements.status.textContent =
                `Weather code: ${data.weather_code}`;
        }

        if (elements.time) {
            elements.time.textContent =
                `Updated: ${data.time}`;
        }

        if (Array.isArray(data.forecast)) {
            updateRainfallChart(data.forecast);
        }

        console.log("Weather loaded:", location);

    } catch (error) {
        console.error("Weather error:", error);

        const status = document.getElementById("weather-status");

        if (status) {
            status.textContent =
                "Unable to load weather information.";
        }
    }
}

// ==========================================
// LOCATION MAP
// ==========================================

function initializeMap() {
    const mapElement = document.getElementById("map");

    if (!mapElement || typeof L === "undefined") {
        console.warn("Map or Leaflet library unavailable.");
        return;
    }

    if (floodMap) {
        floodMap.remove();
    }

    floodMap = L.map("map").setView(
        [13.0827, 80.2707],
        10
    );

    L.tileLayer(
        "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
            attribution: "&copy; OpenStreetMap contributors"
        }
    ).addTo(floodMap);

    Object.entries(locations).forEach(([name, coordinates]) => {
        L.marker(coordinates)
            .addTo(floodMap)
            .bindPopup(`<b>${name}</b>`);
    });
}

// ==========================================
// RAINFALL CHART
// ==========================================

function updateRainfallChart(forecast) {
    const canvas = document.getElementById("rainChart");

    if (!canvas || typeof Chart === "undefined") {
        console.warn("Chart.js or rainfall canvas unavailable.");
        return;
    }

    const labels = forecast.map(item =>
        item.time ? item.time.substring(11, 16) : ""
    );

    const values = forecast.map(item =>
        Number(item.rainfall ?? item.precipitation ?? 0)
    );

    if (rainChart) {
        rainChart.destroy();
    }

    rainChart = new Chart(canvas, {
        type: "line",

        data: {
            labels: labels,

            datasets: [{
                label: "Rainfall (mm)",
                data: values,
                borderWidth: 2,
                tension: 0.3,
                fill: false
            }]
        },

        options: {
            responsive: true,

            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

// ==========================================
// HISTORICAL RAINFALL ANALYSIS
// ==========================================

async function loadRainfallAnalysis() {
    const status = document.getElementById("analysis-status");

    const tableBody = document.getElementById(
        "rainfall-table-body"
    );

    try {
        const data = await fetchJSON("/api/rainfall-analysis");

        if (status) {
            status.textContent = "Rainfall analysis loaded.";
        }

        if (!tableBody) return;

        tableBody.innerHTML = "";

        const records = Array.isArray(data)
            ? data
            : (data.data || data.records || []);

        records.forEach(record => {
            const row = document.createElement("tr");

            Object.values(record).forEach(value => {
                const cell = document.createElement("td");
                cell.textContent = value ?? "-";
                row.appendChild(cell);
            });

            tableBody.appendChild(row);
        });

    } catch (error) {
        console.error("Rainfall analysis error:", error);

        if (status) {
            status.textContent =
                "Unable to load historical rainfall analysis.";
        }
    }
}

// ==========================================
// FLOOD REPORT SUBMISSION
// ==========================================

function setupFloodReportForm() {
    const form = document.getElementById("flood-report-form");

    if (!form) {
        console.warn("Flood report form not found.");
        return;
    }

    form.addEventListener("submit", async function(event) {
        event.preventDefault();

        const locationField =
            document.getElementById("report-location");

        const descriptionField =
            document.getElementById("report-description");

        const statusElement =
            document.getElementById("report-status");

        const submitButton =
            form.querySelector('button[type="submit"]');

        if (!locationField || !descriptionField) {
            if (statusElement) {
                statusElement.textContent =
                    "Report form fields are missing.";
            }
            return;
        }

        const location = locationField.value.trim();
        const description = descriptionField.value.trim();

        if (
            !Object.prototype.hasOwnProperty.call(
                locations,
                location
            ) ||
            !description
        ) {
            if (statusElement) {
                statusElement.textContent =
                    "Select a valid location and enter a description.";
            }
            return;
        }

        try {
            if (statusElement) {
                statusElement.textContent = "Submitting report...";
            }

            if (submitButton) {
                submitButton.disabled = true;
                submitButton.textContent = "Submitting...";
            }

            const result = await fetchJSON("/api/flood-report", {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    location: location,
                    description: description
                })
            });

            if (!result.success) {
                throw new Error(
                    result.message || "Report submission failed."
                );
            }

            if (statusElement) {
                statusElement.textContent =
                    "Report submitted successfully! Status: Pending verification.";
            }

            form.reset();

            await loadAgentDashboard();

        } catch (error) {
            console.error("Flood report error:", error);

            if (statusElement) {
                statusElement.textContent =
                    error.message || "Unable to submit report.";
            }

        } finally {
            if (submitButton) {
                submitButton.disabled = false;
                submitButton.textContent = "Submit Report";
            }
        }
    });
}

// ==========================================
// FIVE SPECIALIZED AGENTS
// ==========================================

async function loadAgentDashboard() {
    const dashboard = document.getElementById("agent-dashboard");

    if (!dashboard) return;

    dashboard.innerHTML = "<p>Running FloodGuard agents...</p>";

    try {
        const data = await fetchJSON("/api/agent/analyze");

        dashboard.innerHTML = "";

        const heading = document.createElement("h2");
        heading.textContent = "FloodGuard AI Agents";
        dashboard.appendChild(heading);

        const agentResults = data.agent_results || {};

        const agents = [
            "Weather Agent",
            "Rainfall Analysis Agent",
            "Flood Report Agent",
            "Evidence Assessment Agent",
            "Alert Agent"
        ];

        agents.forEach(agentName => {
            const card = document.createElement("div");
            card.className = "agent-card";

            const title = document.createElement("h3");
            title.textContent = agentName;

            const details = document.createElement("p");

            const matchingKey = Object.keys(agentResults).find(
                key =>
                    key.toLowerCase().replace(/_/g, " ") ===
                    agentName.toLowerCase()
            );

            const result = matchingKey
                ? agentResults[matchingKey]
                : null;

            details.textContent = result
                ? `Status: ${result.status || "Completed"}`
                : "Agent information available in analysis response.";

            card.appendChild(title);
            card.appendChild(details);

            dashboard.appendChild(card);
        });

        displayAgentTrace(data);
        displayCommunicationLog(data);

    } catch (error) {
        console.error("Agent dashboard error:", error);

        dashboard.innerHTML =
            "<h2>FloodGuard AI Agents</h2>" +
            "<p>Unable to load agent information.</p>";
    }
}

// ==========================================
// AGENT DECISION TRACE
// ==========================================

function displayAgentTrace(data) {
    const traceElement = document.getElementById(
        "decision-trace-content"
    );

    if (!traceElement) return;

    traceElement.innerHTML = "";

    const trace = data.decision_trace || [];

    if (trace.length === 0) {
        traceElement.textContent =
            "No decision trace information available.";
        return;
    }

    trace.forEach(item => {
        const paragraph = document.createElement("p");

        paragraph.textContent =
            typeof item === "string"
                ? item
                : JSON.stringify(item);

        traceElement.appendChild(paragraph);
    });
}

// ==========================================
// AGENT COMMUNICATION LOG
// ==========================================

function displayCommunicationLog(data) {
    const logElement = document.getElementById(
        "communication-log-content"
    );

    if (!logElement) return;

    logElement.innerHTML = "";

    const log = data.communication_log || [];

    log.forEach(item => {
        const paragraph = document.createElement("p");

        paragraph.textContent =
            typeof item === "string"
                ? item
                : JSON.stringify(item);

        logElement.appendChild(paragraph);
    });
}

// ==========================================
// LOCATION SELECTOR
// ==========================================

function setupLocationSelector() {
    const selector = document.getElementById("location");

    if (!selector) return;

    selector.addEventListener("change", function() {
        loadWeather(this.value);
    });
}

// ==========================================
// ANDROID PWA SERVICE WORKER
// ==========================================

function registerFloodGuardPWA() {
    if (!("serviceWorker" in navigator)) {
        console.warn("Service workers are not supported.");
        return;
    }

    window.addEventListener("load", async function() {
        try {
            const registration =
                await navigator.serviceWorker.register(
                    "/service-worker.js"
                );

            console.log(
                "FloodGuard PWA registered:",
                registration.scope
            );

        } catch (error) {
            console.error(
                "PWA registration failed:",
                error
            );
        }
    });
}

// ==========================================
// APPLICATION STARTUP
// ==========================================

document.addEventListener("DOMContentLoaded", function() {
    console.log("FloodGuard application started.");

    initializeMap();

    setupFloodReportForm();

    setupLocationSelector();

    const selector = document.getElementById("location");

    const selectedLocation = selector
        ? selector.value
        : "Chennai";

    loadWeather(
        Object.prototype.hasOwnProperty.call(
            locations,
            selectedLocation
        )
            ? selectedLocation
            : "Chennai"
    );

    loadRainfallAnalysis();

    loadAgentDashboard();

    registerFloodGuardPWA();
});
