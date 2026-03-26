import random
import math
import heapq
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.spinner import Spinner
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.utils import get_color_from_hex
from kivy.graphics import Color, RoundedRectangle


# --- Backend Data Classes ---
class ParkingSlot:
    """Represents a single parking slot with its properties."""
    def __init__(self, slot_id: str, vehicle_type: str):
        self.slot_id      = slot_id
        self.vehicle_type = vehicle_type
        self.occupied     = False


class ParkingLot:
    """Represents a parking lot containing multiple parking slots."""
    def __init__(self, name: str):
        self.name  = name
        self.slots = []

    def add_slot(self, slot: ParkingSlot):
        self.slots.append(slot)


def build_graph(lot: ParkingLot) -> dict:
    """Builds a weighted adjacency-list graph for a parking lot."""
    graph = {
        'Entrance': {'J1': 10},
        'J1':       {'Entrance': 10, 'J2': 15},
        'J2':       {'J1': 15},
    }
    for slot in lot.slots:
        index = int(slot.slot_id.rsplit('-', 1)[-1])
        if slot.vehicle_type == '4-wheeler':
            dist = 5 + index
            graph[slot.slot_id]       = {'J1': dist}
            graph['J1'][slot.slot_id] = dist
        else:
            dist = 8 + index
            graph[slot.slot_id]       = {'J2': dist}
            graph['J2'][slot.slot_id] = dist
    return graph


def dijkstra(graph: dict, start_node: str) -> dict:
    """Computes shortest distances from start_node to every other node."""
    distances = {node: float('inf') for node in graph}
    distances[start_node] = 0
    pq = [(0, start_node)]
    while pq:
        dist, node = heapq.heappop(pq)
        if dist > distances[node]:
            continue
        for neighbour, weight in graph[node].items():
            new_dist = dist + weight
            if new_dist < distances.get(neighbour, float('inf')):
                distances[neighbour] = new_dist
                heapq.heappush(pq, (new_dist, neighbour))
    return distances


# --- Main GUI Application Class ---
class ParkingAppGUI(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding = dp(20)
        self.spacing = dp(15)
        self.recommended_slot = None

        self.colors = {
            "background":  get_color_from_hex("#0F111A"),
            "primary":     get_color_from_hex("#00FFD1"),
            "secondary":   get_color_from_hex("#AAAAFF"),
            "card_bg":     get_color_from_hex("#1E212D"),
            "popup_bg":    get_color_from_hex("#2A2D3A"),
            "text":        get_color_from_hex("#EAEAEA"),
            "available":   get_color_from_hex("#00FF7F"),
            "occupied":    get_color_from_hex("#FF4C4C"),
            "spinner_bg":  get_color_from_hex("#2A2D3A"),
            "recommended": get_color_from_hex("#D4A2F5"),
        }
        Window.clearcolor = self.colors["background"]

        self.parking_lots = []
        self.graphs = {}
        self._create_parking_lots()
        self._create_graph_models()
        self._build_ui()
        self.update_display()

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_ui(self):
        """Constructs the entire user interface."""
        # Header
        header = BoxLayout(size_hint_y=None, height=dp(60))
        header.add_widget(Label(
            text="[b]University Smart Parking[/b]",
            font_size='32sp', color=self.colors["primary"], markup=True
        ))
        self.add_widget(header)

        # Filters
        filter_layout = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(20))
        filter_layout.add_widget(Label(text="Filter by Lot:", size_hint_x=0.3, color=self.colors["text"]))
        self.lot_filter = Spinner(
            text="All Lots",
            values=["All Lots"] + [lot.name for lot in self.parking_lots],
            size_hint_x=0.7,
            background_color=self.colors["spinner_bg"],
            color=self.colors["primary"],
        )
        filter_layout.add_widget(self.lot_filter)
        filter_layout.add_widget(Label(text="Filter by Type:", size_hint_x=0.3, color=self.colors["text"]))
        self.vehicle_filter = Spinner(
            text="All Vehicles",
            values=["All Vehicles", "2-wheeler", "4-wheeler"],
            size_hint_x=0.7,
            background_color=self.colors["spinner_bg"],
            color=self.colors["primary"],
        )
        filter_layout.add_widget(self.vehicle_filter)
        self.lot_filter.bind(text=self.update_display)
        self.vehicle_filter.bind(text=self.update_display)
        self.add_widget(filter_layout)

        # "Find Closest" Button Section
        find_closest_layout = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        find_closest_layout.add_widget(Label(text="Find Closest Slot:", color=self.colors["text"]))
        btn_2w = Button(text="2-Wheeler", on_press=lambda x: self.find_closest_slot("2-wheeler"))
        btn_4w = Button(text="4-Wheeler", on_press=lambda x: self.find_closest_slot("4-wheeler"))
        find_closest_layout.add_widget(btn_2w)
        find_closest_layout.add_widget(btn_4w)
        self.add_widget(find_closest_layout)

        # Main Scrollable Area for Parking Cards
        scroll_view = ScrollView(do_scroll_x=False, bar_width=dp(10), bar_color=self.colors["primary"])
        self.lot_cards_layout = GridLayout(cols=1, spacing=dp(15), size_hint_y=None)
        self.lot_cards_layout.bind(minimum_height=self.lot_cards_layout.setter('height'))
        scroll_view.add_widget(self.lot_cards_layout)
        self.add_widget(scroll_view)

        # Status Label at the bottom
        self.status_label = Label(
            text="Welcome! Select a lot and vehicle type to begin.",
            size_hint_y=None, height=dp(40),
            color=self.colors["secondary"],
        )
        self.add_widget(self.status_label)

    # ------------------------------------------------------------------
    # Data Initialisation
    # ------------------------------------------------------------------
    def _create_parking_lots(self):
        """Creates the parking lot and slot objects and sets their initial state."""
        lot_data = {
            "Campus Main (A)":    {"2W": 20, "4W": 12},
            "Hostel Block (B)":   {"2W": 30, "4W": 15},
            "Faculty Quarters (C)": {"2W": 15, "4W": 25},
        }
        for lot_name, counts in lot_data.items():
            lot = ParkingLot(lot_name)
            lot_prefix = lot_name.split('(')[1][0]
            for i in range(1, counts["2W"] + 1):
                lot.add_slot(ParkingSlot(f"{lot_prefix}-2W-{i:02d}", "2-wheeler"))
            for i in range(1, counts["4W"] + 1):
                lot.add_slot(ParkingSlot(f"{lot_prefix}-4W-{i:02d}", "4-wheeler"))
            for slot in lot.slots:
                if random.random() < 0.4:
                    slot.occupied = True
            self.parking_lots.append(lot)

    def _create_graph_models(self):
        """Creates a weighted graph for each parking lot (delegated to backend)."""
        for lot in self.parking_lots:
            self.graphs[lot.name] = build_graph(lot)

    # ------------------------------------------------------------------
    # Core Logic
    # ------------------------------------------------------------------
    def find_closest_slot(self, vehicle_type):
        """Finds the closest available slot using Dijkstra's algorithm."""
        self.recommended_slot = None

        current_lot_name = self.lot_filter.text
        if current_lot_name == "All Lots":
            self.status_label.text = "ℹ️ Please select a specific lot to find the closest slot."
            self.status_label.color = self.colors["secondary"]
            return

        target_lot   = next((lot for lot in self.parking_lots if lot.name == current_lot_name), None)
        target_graph = self.graphs.get(current_lot_name)

        if not target_lot or not target_graph:
            self.status_label.text = f"❌ Error: Cannot find data for {current_lot_name}."
            self.status_label.color = self.colors["occupied"]
            return

        available_slots = [
            s.slot_id for s in target_lot.slots
            if not s.occupied and s.vehicle_type == vehicle_type
        ]
        if not available_slots:
            self.status_label.text = f"❌ No available {vehicle_type} slots in {current_lot_name}."
            self.status_label.color = self.colors["occupied"]
            self.update_display()
            return

        distances = dijkstra(target_graph, 'Entrance')
        closest_slot = min(available_slots, key=lambda sid: distances.get(sid, float('inf')))
        min_dist = distances.get(closest_slot, float('inf'))

        if min_dist < float('inf'):
            self.recommended_slot = closest_slot
            self.status_label.text = (
                f"✅ Closest in {current_lot_name}: {closest_slot} (Distance: {min_dist})."
            )
            self.status_label.color = self.colors["recommended"]
        else:
            self.status_label.text = "Error: Could not calculate distances for available slots."
            self.status_label.color = self.colors["occupied"]

        self.update_display()

    # ------------------------------------------------------------------
    # Display / Rendering
    # ------------------------------------------------------------------
    def update_display(self, *args):
        """Redraws the parking lot display based on current filters and state."""
        self.lot_cards_layout.clear_widgets()
        lot_filter     = self.lot_filter.text
        vehicle_filter = self.vehicle_filter.text

        lots_to_display = (
            self.parking_lots
            if lot_filter == "All Lots"
            else [lot for lot in self.parking_lots if lot.name == lot_filter]
        )

        for lot in lots_to_display:
            lot_card = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(15), size_hint_y=None)
            card_height = dp(15) + dp(40) + dp(15)

            # Rounded card background — uses a local helper to avoid self.rect clobber bug
            self._apply_card_bg(lot_card)

            total    = len(lot.slots)
            occupied = sum(1 for s in lot.slots if s.occupied)

            header    = BoxLayout(size_hint_y=None, height=dp(40))
            left_lbl  = Label(
                text=f"[b]{lot.name}[/b]", font_size='20sp',
                color=self.colors["primary"], markup=True, halign='left'
            )
            right_lbl = Label(
                text=f"Available: {total - occupied}/{total}", font_size='16sp',
                color=self.colors["available"] if (total - occupied) > 0 else self.colors["occupied"],
                halign='right'
            )
            left_lbl.bind(width=lambda l, w: setattr(l, 'text_size', (w, None)))
            right_lbl.bind(width=lambda l, w: setattr(l, 'text_size', (w, None)))
            header.add_widget(left_lbl)
            header.add_widget(right_lbl)
            lot_card.add_widget(header)

            types_to_show = (
                ['2-wheeler', '4-wheeler'] if vehicle_filter == 'All Vehicles'
                else [vehicle_filter]
            )

            for v_type in types_to_show:
                slots_of_type = [s for s in lot.slots if s.vehicle_type == v_type]
                if not slots_of_type:
                    continue

                card_height += dp(25) + dp(10)
                type_lbl = Label(
                    text=f"{v_type.title()} Slots:",
                    size_hint_y=None, height=dp(25),
                    color=self.colors["secondary"], halign='left'
                )
                type_lbl.bind(width=lambda l, w: setattr(l, 'text_size', (w, None)))
                lot_card.add_widget(type_lbl)

                grid = GridLayout(cols=10, spacing=dp(10), size_hint_y=None)
                grid.bind(minimum_height=grid.setter('height'))

                for slot in slots_of_type:
                    if slot.slot_id == self.recommended_slot:
                        btn_color = self.colors["recommended"]
                    elif slot.occupied:
                        btn_color = self.colors["occupied"]
                    else:
                        btn_color = self.colors["available"]

                    btn = Button(
                        text=slot.slot_id.split('-')[-1],
                        background_color=btn_color,
                        color=self.colors["background"],
                        bold=True,
                        size_hint_y=None, height=dp(40),
                        background_normal='',
                    )
                    btn.bind(on_press=lambda instance, s=slot: self.show_confirmation_popup(s))
                    grid.add_widget(btn)

                lot_card.add_widget(grid)
                num_rows    = math.ceil(len(slots_of_type) / grid.cols)
                grid_height = (num_rows * dp(40)) + ((num_rows - 1) * dp(10)) if num_rows > 0 else 0
                card_height += grid_height

            lot_card.height = card_height
            self.lot_cards_layout.add_widget(lot_card)

    @staticmethod
    def _apply_card_bg(widget):
        """Draws and keeps a rounded rectangle background on a widget.
        
        Extracted to avoid the self.rect clobber bug present when this logic
        was inlined inside an update_display loop.
        """
        def _draw(instance, _value=None):
            instance.canvas.before.clear()
            with instance.canvas.before:
                Color(rgba=get_color_from_hex("#1E212D"))
                RoundedRectangle(pos=instance.pos, size=instance.size, radius=[dp(15)])

        widget.bind(pos=_draw, size=_draw)
        _draw(widget)

    def show_confirmation_popup(self, slot):
        """Displays a popup to confirm reserving or freeing a slot."""
        if slot.occupied:
            title, msg, btn_txt = "Free Up Slot", f"Make [b]{slot.slot_id}[/b] available?", "Free Slot"
        else:
            title, msg, btn_txt = "Confirm Reservation", f"Reserve slot [b]{slot.slot_id}[/b]?", "Confirm"

        content = BoxLayout(orientation='vertical', spacing=dp(15), padding=dp(10))
        content.add_widget(Label(text=msg, markup=True, color=self.colors["text"]))

        buttons     = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        confirm_btn = Button(
            text=btn_txt,
            background_color=self.colors["primary"],
            color=self.colors["background"],
            bold=True, background_normal='',
        )
        cancel_btn = Button(
            text="Cancel",
            background_color=self.colors["spinner_bg"],
            bold=True, background_normal='',
        )
        buttons.add_widget(confirm_btn)
        buttons.add_widget(cancel_btn)
        content.add_widget(buttons)

        popup = Popup(
            title=title,
            title_color=self.colors["primary"],
            content=content,
            size_hint=(0.5, 0.4),
            background_color=self.colors["popup_bg"],
            separator_color=[0, 0, 0, 0],
        )

        def confirm_action(instance):
            slot.occupied = not slot.occupied
            state = 'reserved' if slot.occupied else 'freed'
            self.status_label.text  = f"✅ Slot {slot.slot_id} {state}."
            self.status_label.color = (
                self.colors["available"] if slot.occupied else self.colors["secondary"]
            )
            self.recommended_slot = None
            popup.dismiss()
            self.update_display()

        confirm_btn.bind(on_press=confirm_action)
        cancel_btn.bind(on_press=popup.dismiss)
        popup.open()


# --- App Entry Point ---
class SmartParkingApp(App):
    def build(self):
        return ParkingAppGUI()


if __name__ == "__main__":
    Window.size = (950, 800)
    SmartParkingApp().run()