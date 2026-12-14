const icons = ["❄", "▣", "☼", "⌁"];
async function loadDashboard() {
  const container = document.querySelector("#appliances");
  try {
    const response = await fetch("/api/dashboard");
    if (!response.ok) throw new Error("Unable to load dashboard");
    const data = await response.json();
    document.querySelector("#total-power").textContent = `${data.total_power_w} W`;
    document.querySelector("#today-kwh").textContent = `${data.today_kwh} kWh`;
    document.querySelector("#monthly-kwh").textContent = `${data.monthly_kwh} kWh`;
    document.querySelector("#device-count").textContent = `${data.appliances.length} devices`;
    container.replaceChildren(...data.appliances.map((device, index) => {
      const row = document.createElement("div"); row.className = "appliance";
      const details = document.createElement("div"); details.className = "device";
      const icon = document.createElement("span"); icon.className = "icon"; icon.textContent = icons[index % icons.length];
      const labels = document.createElement("div");
      const name = document.createElement("b"); name.textContent = device.name;
      const power = document.createElement("small"); power.textContent = `${device.power_w} W`;
      labels.append(name, power); details.append(icon, labels);
      const button = document.createElement("button"); button.className = `state${device.is_on ? "" : " off"}`; button.textContent = device.is_on ? "On" : "Off"; button.setAttribute("aria-label", `Toggle ${device.name}`);
      button.addEventListener("click", async () => {
        const result = await fetch(`/api/appliances/${device.id}/toggle`, { method: "POST" });
        if (result.ok) loadDashboard();
      });
      row.append(details, button); return row;
    }));
  } catch { container.textContent = "Dashboard data is unavailable. Start the Flask server and try again."; }
}
loadDashboard();
