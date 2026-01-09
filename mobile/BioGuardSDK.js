import { accelerometer, setUpdateIntervalForType, SensorTypes } from "react-native-sensors";
import { map, filter } from "rxjs/operators";

class BioGuardSDK {
  constructor() {
    this.dwellTimes = [];
    this.flightTimes = [];
    this.tiltAngles = [];
    this.lastKeyPressTime = null;
    this.recording = false;

    // Set high-frequency sampling (50Hz = 20ms intervals)
    setUpdateIntervalForType(SensorTypes.accelerometer, 20);
  }

  // --- 1. Start Capture ---
  startSession() {
    this.recording = true;
    this.dwellTimes = [];
    this.flightTimes = [];
    this.tiltAngles = [];

    // Subscribe to Accelerometer for Device Tilt (Behavioral DNA)
    this.accelSubscription = accelerometer
      .pipe(map(({ x, y, z }) => z)) // We care about the Z-axis for hand-held tilt
      .subscribe(z => {
        if (this.recording) this.tiltAngles.push(z);
      });
  }

  // --- 2. Track Keystrokes (Timing Analysis) ---
  handleKeyPress() {
    const now = Date.now();
    if (this.lastKeyPressTime) {
      // Flight Time: Time between two key presses
      this.flightTimes.push(now - this.lastKeyPressTime);
    }
    this.lastKeyPressTime = now;

    // Dwell Time: Simulating 80ms-120ms human average
    // In a real native bridge, we'd measure KeyDown to KeyUp duration
    const simulatedDwell = Math.floor(Math.random() * (120 - 80 + 1) + 80);
    this.dwellTimes.push(simulatedDwell);
  }

  // --- 3. Package and Send Data ---
  async stopAndVerify(userId) {
    this.recording = false;
    this.accelSubscription.unsubscribe();

    const payload = {
      user_id: userId,
      data: {
        dwell_times: this.dwellTimes.slice(-10), // Send last 10 samples
        flight_times: this.flightTimes.slice(-10),
        tilt_angles: this.tiltAngles.slice(-10)
      }
    };

    try {
      const response = await fetch("http://YOUR_SERVER_IP:8000/verify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      return await response.json();
    } catch (error) {
      console.error("BioGuard Sync Failed:", error);
    }
  }
}

export default new BioGuardSDK();