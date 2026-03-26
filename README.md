# 🅿️ University Smart Parking System

A desktop/mobile parking slot allocation app built with **Python + Kivy**, using **Dijkstra's algorithm** to recommend the closest available slot to the entrance.

---

## Features

- 🗺️ Three parking lots — Campus Main, Hostel Block, Faculty Quarters
- 🚗 Separate 2-wheeler and 4-wheeler slot management
- 📍 **Find Closest Slot** — runs Dijkstra's shortest-path on an internal graph to recommend the nearest open slot
- 🔴🟢 Visual slot grid — colour-coded (available / occupied / recommended)
- 🖱️ Click any slot to reserve or free it via a confirmation popup
- 🔎 Filter by lot and vehicle type

---

## Project Structure

```
smart-parking/
├── SPS.py              # Full application — data classes, graph logic, and GUI
├── requirements.txt    # Python dependencies
├── buildozer.spec      # Android packaging config (optional)
└── .gitignore
```

---

## Getting Started

### Prerequisites

- Python 3.10 or newer
- pip

### Installation

```bash
git clone https://github.com/<your-username>/smart-parking.git
cd smart-parking
pip install -r requirements.txt
```

### Run

```bash
python SPS.py
```

---

## Algorithm

Each parking lot is modelled as a weighted graph:

```
Entrance ──10── J1 ──15── J2
                │           │
          4-wheeler    2-wheeler
           slots         slots
```

**Dijkstra's algorithm** runs from the `Entrance` node and returns the shortest distance to every slot. The app picks the available slot with the minimum distance.

---

## Android Build (optional)

```bash
pip install buildozer
buildozer android debug
```

The generated `.apk` will be in the `bin/` folder.

---

## License

MIT — feel free to use and modify.