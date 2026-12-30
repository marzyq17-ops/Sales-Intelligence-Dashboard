"""Group items into categories (keyword rules) and count units sold."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "processed" / "clean_sales.csv"
OUT = ROOT / "data" / "processed" / "item_categories.csv"

# Order matters: the first matching rule wins
RULES = [
    ("Health, Beauty & Personal", r"HOT WATER BOTTLE|HOTTIE|WARMER|TISSUE|PLASTER|SOAP|BATH|LIP|SPONGE|TOILET|COSMETIC|SEWING|FIRST AID"),
    ("Bags & Luggage", r"\bBAGS?\b(?! OF)|SHOPPER|BACKPACK|PURSE|WALLET|PASSPORT|LUGGAGE|SATCHEL|SUITCASE"),
    ("Candles & Lighting", r"CANDLE|T-?LIGHT|LANTERN|\bLIGHTS?\b|LAMP|INCENSE|VOTIVE"),
    ("Jewellery & Accessories", r"NECKL|BRACELET|EARRING|\bRING\b|BROOCH|PENDANT|LARIAT|\bHAIR|SCARF|SUNGLASSES|UMBRELLA|PONCHO|PARASOL|\bFAN\b|KEY ?RING|PHONE CHA|BANGLE"),
    ("Stationery & Cards", r"\bCARDS?\b(?! HOLDER)|\bWRAP\b|GIFT ?WRAP|WRAPPING|\bTAGS?\b|PENCIL|\bPENS?\b|NOTEBOOK|MEMO|JOURNAL|STICKER|ERASER|CRAYON|CHALK|RULER|INVITE|ENVELOPE|HIGHLIGHTER|CALCULATOR|\bTAPE\b|RIBBON|STAMP|WRITING|NOTE ?PAD"),
    ("Toys, Games & Craft", r"\bTOY|\bGAME|GLIDER|PUZZLE|JIGSAW|DOLL(?!Y)|PAINT SET|COLOURING|CRAFT|DOMINOES|HARMONICA|MARBLES|SKIPPING|SKITTLE|BINGO|SNAP|ROUNDERS|SKETCH|MODELLING|HELICOPTER|DRAWING SLATE|KNITTING|PATCHES|GUMBALL(?! COAT)|BUBBLE ?GUM|\bKIT\b(?!CHEN)"),
    ("Kitchen & Dining", r"CAKE|MUG|\bCUPS?\b|PLATE|BOWL|NAPKIN|DOILIES|CUTLERY|\bTEA|COFFEE|\bJAM\b|LUNCH|SNACK|\bJAR\b|BOTTLE(?!.*HOT)|GLASS(?:ES)?$|JUG|APRON|BAKING|MOULD|COOKIE|CUTTER|KITCHEN|SPOON|FORK|DISH|\bTIN\b|TRAY|TABLE ?CLOTH|RECIPE|EGG|COASTER|STRAW|PANTRY|TEAPOT|SAUCER|PICNIC|CHOPSTICK|FOOD|POPCORN|MILK|SUGAR"),
    ("Home Decor", r"HEART|DECORATION|FRAME|\bSIGN\b|MIRROR|CLOCK|HOOK|DRAWER|CABINET|SHELF|CUSHION|DOORMAT|DOORSTOP|GARLAND|BUNTING|ORNAMENT|WICKER|BIRD|HOLDER|WALL|CANVAS|PICTURE|\bART\b|FLOWER|TREE|\bSTAR|CHRISTMAS|EASTER|WREATH|TRINKET|\bBOX|BASKET|STORAGE|HANGER|KNOB|MAGNET|COAT RACK|PEGS|BOARD|PLANT|GARDEN|STOOL|CHAIR|TABLE|CURTAIN|QUILT|VASE"),
]


def main():
    df = pd.read_csv(CSV, dtype={"StockCode": str}, low_memory=False)
    df["sold"] = df["Quantity"].where(~df["IsCancellation"], 0)
    df["returned"] = -df["Quantity"].where(df["IsCancellation"], 0)

    items = df.groupby("StockCode").agg(
        description=("Description", "last"), sold=("sold", "sum"),
        returned=("returned", "sum"), net=("Quantity", "sum")).reset_index()

    text = items["description"].fillna("").str.upper()
    items["category"] = "Others"
    for name, pattern in RULES:
        match = (items["category"] == "Others") & text.str.contains(pattern, regex=True)
        items.loc[match, "category"] = name

    summary = items.groupby("category").agg(
        items=("StockCode", "count"), sold=("sold", "sum"),
        returned=("returned", "sum"), net=("net", "sum"))
    summary = summary.sort_values("net", ascending=False)
    summary.loc["TOTAL"] = summary.sum()
    print(summary.to_string())

    items.sort_values(["category", "net"], ascending=[True, False]).to_csv(OUT, index=False)
    print(f"\nSaved item list: {OUT}")


if __name__ == "__main__":
    main()