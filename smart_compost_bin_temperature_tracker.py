"""Smart Compost Bin Temperature Tracker - phases, C:N ratio and advice."""
from dataclasses import dataclass
from statistics import mean

# (carbon %, nitrogen %) on a dry-weight basis, typical values
FEEDSTOCKS = {
    "dry_leaves": (50, 0.8), "kitchen_scraps": (45, 2.5),
    "grass_clippings": (45, 2.4), "cow_dung": (35, 1.8),
    "straw": (48, 0.6), "vegetable_peels": (42, 2.0),
    "coffee_grounds": (48, 2.3), "sawdust": (55, 0.1),
}

@dataclass
class Reading:
    day: int
    temp_c: float
    moisture_percent: float
    ambient_c: float = 30.0

def phase_of(temp_c):
    if temp_c < 25: return "dormant / too cold"
    if temp_c < 45: return "mesophilic (warming up)"
    if temp_c <= 65: return "thermophilic (active, kills pathogens)"
    return "overheating (turn and add water/browns)"

class CompostBin:
    def __init__(self, name, volume_litres=200):
        self.name = name
        self.volume_litres = volume_litres
        self.readings = []
    def add_reading(self, day, temp_c, moisture_percent, ambient_c=30.0):
        self.readings.append(Reading(day, temp_c, moisture_percent, ambient_c))
        self.readings.sort(key=lambda r: r.day)
    @property
    def latest(self): return self.readings[-1]
    def peak_temp(self): return max(r.temp_c for r in self.readings)
    def days_above(self, threshold=55):
        return sum(1 for r in self.readings if r.temp_c >= threshold)
    def pathogen_safe(self):
        """Common rule: >=55 C for at least 3 days kills most pathogens/weed seeds."""
        return self.days_above(55) >= 3
    def temp_trend_per_day(self, last_n=5):
        recent = self.readings[-last_n:]
        if len(recent) < 2: return 0.0
        span = recent[-1].day - recent[0].day or 1
        return round((recent[-1].temp_c - recent[0].temp_c) / span, 2)
    def moisture_advice(self):
        m = self.latest.moisture_percent
        if m < 40: return f"too dry ({m}%) - sprinkle water, aim 50-60%"
        if m <= 60: return f"ideal moisture ({m}%) - like a wrung-out sponge"
        return f"too wet ({m}%) - mix in dry leaves/straw, turn for air"
    def turning_advice(self):
        temp, trend = self.latest.temp_c, self.temp_trend_per_day()
        if temp > 65: return "TURN NOW - overheating, microbes are dying"
        if temp >= 55 and trend < -1: return "turn soon - temperature falling, oxygen running low"
        if 45 <= temp < 55 and trend > 0: return "leave it - heating nicely toward thermophilic"
        if temp < 35 and self.latest.day > 20: return "curing stage - turn weekly only"
        if temp < 35: return "not heating - add greens (nitrogen), check moisture and pile size"
        return "monitor daily, turn every 3-4 days"
    def maturity_percent(self):
        """Rough progress: heat history + cooling toward ambient."""
        heat_score = min(self.days_above(45) / 14, 1.0) * 60
        cool_score = 40 if self.latest.temp_c <= self.latest.ambient_c + 8 else 15
        return round(min(heat_score + cool_score, 100))
    def report(self):
        r = self.latest
        print(f"\nBin: {self.name} ({self.volume_litres} L), day {r.day}")
        print(f"  Temperature : {r.temp_c} C -> {phase_of(r.temp_c)}")
        print(f"  Peak / trend: {self.peak_temp()} C peak, {self.temp_trend_per_day()} C/day")
        print(f"  Days >=55 C : {self.days_above(55)}  Pathogen-safe: {'YES' if self.pathogen_safe() else 'not yet'}")
        print(f"  Moisture    : {self.moisture_advice()}")
        print(f"  Action      : {self.turning_advice()}")
        print(f"  Maturity    : ~{self.maturity_percent()}%")

def cn_ratio(mix_kg):
    """mix_kg: {feedstock: kg}. Returns overall C:N ratio."""
    carbon = sum(kg * FEEDSTOCKS[k][0] for k, kg in mix_kg.items())
    nitrogen = sum(kg * FEEDSTOCKS[k][1] for k, kg in mix_kg.items())
    return round(carbon / nitrogen, 1) if nitrogen else float("inf")

def cn_advice(ratio):
    if ratio < 20: return "too much nitrogen - smells of ammonia; add dry leaves/straw"
    if ratio <= 35: return "ideal range (25-30:1) for fast composting"
    return "too much carbon - slow decomposition; add kitchen scraps/dung"

def main():
    print("=== Smart Compost Bin Temperature Tracker ===")
    bin1 = CompostBin("Backyard bin A")
    temps = [(1, 32, 55), (3, 41, 56), (5, 52, 55), (7, 61, 54), (9, 63, 52),
             (11, 60, 50), (14, 57, 48), (18, 50, 46), (22, 43, 45),
             (28, 37, 44), (35, 33, 42)]
    for day, temp, moist in temps:
        bin1.add_reading(day, temp, moist)
    bin1.report()
    bin2 = CompostBin("Kitchen waste bin B (neglected)")
    for day, temp, moist in [(1, 30, 72), (5, 34, 75), (10, 33, 78), (15, 31, 80)]:
        bin2.add_reading(day, temp, moist)
    bin2.report()
    for label, mix in [("Balanced mix", {"dry_leaves": 10, "kitchen_scraps": 10, "cow_dung": 5}),
                       ("Only leaves + sawdust", {"dry_leaves": 10, "sawdust": 5}),
                       ("Only kitchen scraps", {"kitchen_scraps": 15})]:
        ratio = cn_ratio(mix)
        print(f"\n{label}: C:N = {ratio}:1 -> {cn_advice(ratio)}")

if __name__ == "__main__":
    main()
