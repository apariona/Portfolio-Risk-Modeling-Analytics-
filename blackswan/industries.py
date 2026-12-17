"""French 49-industry labels and names, from Siccodes49.txt (Kenneth R. French Data Library, checked 2026-12-15).

Names are French's. Display overrides correct labels that misdescribe their contents
(DECISIONS D-004 amendment): 'Chips' covers all electronic equipment, not only semiconductors.
"""
NAMES = {
    "Agric": "Agriculture", "Food": "Food Products", "Soda": "Candy & Soda", "Beer": "Beer & Liquor",
    "Smoke": "Tobacco Products", "Toys": "Recreation", "Fun": "Entertainment",
    "Books": "Printing and Publishing", "Hshld": "Consumer Goods", "Clths": "Apparel",
    "Hlth": "Healthcare", "MedEq": "Medical Equipment", "Drugs": "Pharmaceutical Products",
    "Chems": "Chemicals", "Rubbr": "Rubber and Plastic Products", "Txtls": "Textiles",
    "BldMt": "Construction Materials", "Cnstr": "Construction", "Steel": "Steel Works Etc",
    "FabPr": "Fabricated Products", "Mach": "Machinery", "ElcEq": "Electrical Equipment",
    "Autos": "Automobiles and Trucks", "Aero": "Aircraft", "Ships": "Shipbuilding, Railroad Equipment",
    "Guns": "Defense", "Gold": "Precious Metals", "Mines": "Non-Metallic and Industrial Metal Mining",
    "Coal": "Coal", "Oil": "Petroleum and Natural Gas", "Util": "Utilities", "Telcm": "Communication",
    "PerSv": "Personal Services", "BusSv": "Business Services", "Hardw": "Computers",
    "Softw": "Computer Software", "Chips": "Electronic Equipment",
    "LabEq": "Measuring and Control Equipment", "Paper": "Business Supplies",
    "Boxes": "Shipping Containers", "Trans": "Transportation", "Whlsl": "Wholesale", "Rtail": "Retail",
    "Meals": "Restaurants, Hotels, Motels", "Banks": "Banking", "Insur": "Insurance",
    "RlEst": "Real Estate", "Fin": "Trading", "Other": "Almost Nothing",
}


def display_name(label):
    return f"{NAMES.get(label, label)} ({label})"
