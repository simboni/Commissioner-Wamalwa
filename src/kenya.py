"""Kenya's 47 counties as a tile-grid map (one tile per county, placed by
approximate centroid so the country's shape reads at a glance)."""
import math

CENTROIDS = {  # (longitude, latitude), approximate
 "Mombasa": (39.66, -4.04), "Kwale": (39.20, -4.18), "Kilifi": (39.60, -3.30), "Tana River": (39.60, -1.50),
 "Lamu": (40.70, -2.10), "Taita Taveta": (38.40, -3.40), "Garissa": (39.90, -0.50), "Wajir": (40.10, 1.70),
 "Mandera": (41.00, 3.50), "Marsabit": (37.80, 2.90), "Isiolo": (38.70, 0.90), "Meru": (37.80, 0.20),
 "Tharaka Nithi": (37.90, -0.30), "Embu": (37.60, -0.60), "Kitui": (38.30, -1.40), "Machakos": (37.40, -1.40),
 "Makueni": (37.80, -2.10), "Nyandarua": (36.50, -0.30), "Nyeri": (37.00, -0.40), "Kirinyaga": (37.30, -0.55),
 "Murang'a": (37.00, -0.80), "Kiambu": (36.80, -1.05), "Turkana": (35.60, 3.30), "West Pokot": (35.30, 1.70),
 "Samburu": (37.00, 1.50), "Trans Nzoia": (35.00, 1.05), "Uasin Gishu": (35.30, 0.50), "Elgeyo Marakwet": (35.60, 0.90),
 "Nandi": (35.10, 0.20), "Baringo": (35.90, 0.80), "Laikipia": (36.80, 0.30), "Nakuru": (36.10, -0.40),
 "Narok": (35.90, -1.20), "Kajiado": (36.80, -2.00), "Kericho": (35.30, -0.40), "Bomet": (35.30, -0.80),
 "Kakamega": (34.80, 0.30), "Vihiga": (34.70, 0.05), "Bungoma": (34.60, 0.70), "Busia": (34.20, 0.40),
 "Siaya": (34.30, 0.00), "Kisumu": (34.80, -0.15), "Homa Bay": (34.50, -0.60), "Migori": (34.40, -1.10),
 "Kisii": (34.80, -0.70), "Nyamira": (35.00, -0.60), "Nairobi": (36.82, -1.29),
}
ABBR = {"Tharaka Nithi": "THN", "Taita Taveta": "TTV", "Tana River": "TNR", "Trans Nzoia": "TRN", "Uasin Gishu": "UGS",
        "Elgeyo Marakwet": "EMK", "West Pokot": "WPK", "Homa Bay": "HBY", "Murang'a": "MRG", "Nairobi": "NBI",
        "Nyandarua": "NDR", "Nyamira": "NYM", "Nyeri": "NYR", "Mandera": "MDR", "Marsabit": "MSB", "Makueni": "MKN",
        "Machakos": "MKS", "Kakamega": "KKG", "Kajiado": "KJD", "Kirinyaga": "KRG", "Kisumu": "KSM", "Kisii": "KSI",
        "Kitui": "KTI", "Kiambu": "KBU", "Kilifi": "KLF", "Kericho": "KRC", "Kwale": "KWL", "Laikipia": "LKP",
        "Mombasa": "MSA", "Migori": "MGR", "Samburu": "SBR", "Turkana": "TKN", "Vihiga": "VHG", "Bungoma": "BGM",
        "Busia": "BSA", "Siaya": "SYA", "Nandi": "NDI", "Nakuru": "NKR", "Narok": "NRK", "Bomet": "BMT",
        "Baringo": "BRG", "Embu": "EMB", "Meru": "MRU", "Isiolo": "ISL", "Garissa": "GRS", "Wajir": "WJR", "Lamu": "LMU"}

# Hand-placed tile map (rows north→south, columns west→east), one tile per
# county, all 47, contiguous so the shape of Kenya reads at a glance.
LAYOUT = [
    (3, ["Turkana", "Samburu", "Marsabit", "Wajir", "Mandera"]),
    (2, ["West Pokot", "Trans Nzoia", "Elgeyo Marakwet", "Baringo", "Isiolo", "Garissa"]),
    (0, ["Busia", "Bungoma", "Kakamega", "Uasin Gishu", "Nandi", "Laikipia", "Meru", "Tharaka Nithi"]),
    (0, ["Siaya", "Vihiga", "Kisumu", "Kericho", "Nakuru", "Nyandarua", "Nyeri", "Kirinyaga", "Embu"]),
    (1, ["Homa Bay", "Kisii", "Nyamira", "Bomet", "Narok", "Murang'a", "Kiambu", "Kitui", "Tana River"]),
    (1, ["Migori"]),
    (7, ["Taita Taveta", "Kilifi"]),
    (7, ["Kwale", "Mombasa"]),
]
ROW5_EAST = (5, ["Kajiado", "Nairobi", "Machakos", "Makueni", "Lamu"])

def grid():
    """{county: (col, row)} from the hand layout."""
    out = {}
    for row, (start, names) in enumerate(LAYOUT):
        for i, n in enumerate(names):
            out[n] = (start + i, row)
    start, names = ROW5_EAST
    for i, n in enumerate(names):
        out[n] = (start + i, 5)
    assert len(out) == 47 and set(out) == set(CENTROIDS), sorted(set(CENTROIDS) - set(out))
    return out

if __name__ == "__main__":
    g = grid(); W = max(v[0] for v in g.values()) + 1; H = max(v[1] for v in g.values()) + 1
    inv = {v: k for k, v in g.items()}
    for y in range(H):
        print(" ".join(ABBR[inv[(x, y)]] if (x, y) in inv else " . " for x in range(W)))
