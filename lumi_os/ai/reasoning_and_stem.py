#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lumi_os/ai/reasoning_and_stem.py
Động cơ Suy luận Khoa học & Kỹ thuật Độc lập 100% Ngoại tuyến (Sprint 11):
1. Bảng Tuần hoàn 118 Nguyên tố Hóa học & Tính Phân tử khối (hỗ trợ ngoặc lồng & muối ngậm nước).
2. Bộ công cụ Điện tử & Robot Di động:
   - Giải mã mã màu điện trở 4 vạch (Việt/Anh)
   - Tính điện trở hạn dòng cho LED + giá trị chuẩn E24
   - Tính năng lượng pin Wh & thời gian chạy ước tính
   - Động học thuận/nghịch Robot Vi sai (Differential Drive Kinematics: v_left, v_right, RPM)
3. Đại số Tuyến tính: Định thức ma trận 2x2 & 3x3, Tích vô hướng / Tích có hướng / Góc giữa 2 vector.
4. Mã hóa / Giải mã Morse Quốc tế & Tra cứu mã ASCII / Unicode / Nhị phân.
"""
import math
import re
from typing import Dict, List, Optional, Tuple

from lumi_os.ai.language import strip_accents


MAX_STEM_INPUT_LEN = 500


# ==============================================================================
# 1. BẢNG TUẦN HOÀN ĐẦY ĐỦ 118 NGUYÊN TỐ HÓA HỌC (Z, Symbol, En, Vi, AtomicMass, Group)
# ==============================================================================
_ELEMENTS_RAW: List[Tuple[int, str, str, str, float, str]] = [
    (1, "H", "Hydrogen", "Hiđro", 1.008, "Phi kim"),
    (2, "He", "Helium", "Heli", 4.0026, "Khí hiếm"),
    (3, "Li", "Lithium", "Liti", 6.94, "Kim loại kiềm"),
    (4, "Be", "Beryllium", "Beri", 9.0122, "Kim loại kiềm thổ"),
    (5, "B", "Boron", "Bo", 10.81, "Á kim"),
    (6, "C", "Carbon", "Cacbon", 12.011, "Phi kim"),
    (7, "N", "Nitrogen", "Nitơ", 14.007, "Phi kim"),
    (8, "O", "Oxygen", "Oxi", 15.999, "Phi kim"),
    (9, "F", "Fluorine", "Flo", 18.998, "Halogen"),
    (10, "Ne", "Neon", "Neon", 20.180, "Khí hiếm"),
    (11, "Na", "Sodium", "Natri", 22.990, "Kim loại kiềm"),
    (12, "Mg", "Magnesium", "Magiê", 24.305, "Kim loại kiềm thổ"),
    (13, "Al", "Aluminum", "Nhôm", 26.982, "Kim loại sau chuyển tiếp"),
    (14, "Si", "Silicon", "Silic", 28.085, "Á kim"),
    (15, "P", "Phosphorus", "Phốt pho", 30.974, "Phi kim"),
    (16, "S", "Sulfur", "Lưu huỳnh", 32.06, "Phi kim"),
    (17, "Cl", "Chlorine", "Clo", 35.45, "Halogen"),
    (18, "Ar", "Argon", "Argon", 39.948, "Khí hiếm"),
    (19, "K", "Potassium", "Kali", 39.098, "Kim loại kiềm"),
    (20, "Ca", "Calcium", "Canxi", 40.078, "Kim loại kiềm thổ"),
    (21, "Sc", "Scandium", "Scandi", 44.956, "Kim loại chuyển tiếp"),
    (22, "Ti", "Titanium", "Titan", 47.867, "Kim loại chuyển tiếp"),
    (23, "V", "Vanadium", "Vanađi", 50.942, "Kim loại chuyển tiếp"),
    (24, "Cr", "Chromium", "Crom", 51.996, "Kim loại chuyển tiếp"),
    (25, "Mn", "Manganese", "Mangan", 54.938, "Kim loại chuyển tiếp"),
    (26, "Fe", "Iron", "Sắt", 55.845, "Kim loại chuyển tiếp"),
    (27, "Co", "Cobalt", "Coban", 58.933, "Kim loại chuyển tiếp"),
    (28, "Ni", "Nickel", "Niken", 58.693, "Kim loại chuyển tiếp"),
    (29, "Cu", "Copper", "Đồng", 63.546, "Kim loại chuyển tiếp"),
    (30, "Zn", "Zinc", "Kẽm", 65.38, "Kim loại chuyển tiếp"),
    (31, "Ga", "Gallium", "Gali", 69.723, "Kim loại sau chuyển tiếp"),
    (32, "Ge", "Germanium", "Gecmani", 72.630, "Á kim"),
    (33, "As", "Arsenic", "Asen", 74.922, "Á kim"),
    (34, "Se", "Selenium", "Selen", 78.971, "Phi kim"),
    (35, "Br", "Bromine", "Brom", 79.904, "Halogen"),
    (36, "Kr", "Krypton", "Krypton", 83.798, "Khí hiếm"),
    (37, "Rb", "Rubidium", "Rubiđi", 85.468, "Kim loại kiềm"),
    (38, "Sr", "Strontium", "Stronti", 87.62, "Kim loại kiềm thổ"),
    (39, "Y", "Yttrium", "Ytri", 88.906, "Kim loại chuyển tiếp"),
    (40, "Zr", "Zirconium", "Zirconi", 91.224, "Kim loại chuyển tiếp"),
    (41, "Nb", "Niobium", "Niobi", 92.906, "Kim loại chuyển tiếp"),
    (42, "Mo", "Molybdenum", "Molipđen", 95.95, "Kim loại chuyển tiếp"),
    (43, "Tc", "Technetium", "Tecneti", 98.0, "Kim loại chuyển tiếp"),
    (44, "Ru", "Ruthenium", "Ruteni", 101.07, "Kim loại chuyển tiếp"),
    (45, "Rh", "Rhodium", "Rođi", 102.91, "Kim loại chuyển tiếp"),
    (46, "Pd", "Palladium", "Palađi", 106.42, "Kim loại chuyển tiếp"),
    (47, "Ag", "Silver", "Bạc", 107.87, "Kim loại chuyển tiếp"),
    (48, "Cd", "Cadmium", "Cađimi", 112.41, "Kim loại chuyển tiếp"),
    (49, "In", "Indium", "Inđi", 114.82, "Kim loại sau chuyển tiếp"),
    (50, "Sn", "Tin", "Thiếc", 118.71, "Kim loại sau chuyển tiếp"),
    (51, "Sb", "Antimony", "Antimon", 121.76, "Á kim"),
    (52, "Te", "Tellurium", "Telu", 127.60, "Á kim"),
    (53, "I", "Iodine", "Iốt", 126.90, "Halogen"),
    (54, "Xe", "Xenon", "Xenon", 131.29, "Khí hiếm"),
    (55, "Cs", "Cesium", "Xesi", 132.91, "Kim loại kiềm"),
    (56, "Ba", "Barium", "Bari", 137.33, "Kim loại kiềm thổ"),
    (57, "La", "Lanthanum", "Lantan", 138.91, "Họ Lantan"),
    (58, "Ce", "Cerium", "Xeri", 140.12, "Họ Lantan"),
    (59, "Pr", "Praseodymium", "Prazeođim", 140.91, "Họ Lantan"),
    (60, "Nd", "Neodymium", "Neođim", 144.24, "Họ Lantan"),
    (61, "Pm", "Promethium", "Prometi", 145.0, "Họ Lantan"),
    (62, "Sm", "Samarium", "Samari", 150.36, "Họ Lantan"),
    (63, "Eu", "Europium", "Europi", 151.96, "Họ Lantan"),
    (64, "Gd", "Gadolinium", "Gađolini", 157.25, "Họ Lantan"),
    (65, "Tb", "Terbium", "Tebi", 158.93, "Họ Lantan"),
    (66, "Dy", "Dysprosium", "Đisprosi", 162.50, "Họ Lantan"),
    (67, "Ho", "Holmium", "Honmi", 164.93, "Họ Lantan"),
    (68, "Er", "Erbium", "Ebi", 167.26, "Họ Lantan"),
    (69, "Tm", "Thulium", "Tuli", 168.93, "Họ Lantan"),
    (70, "Yb", "Ytterbium", "Ytebi", 173.05, "Họ Lantan"),
    (71, "Lu", "Lutetium", "Luteti", 174.97, "Họ Lantan"),
    (72, "Hf", "Hafnium", "Hafini", 178.49, "Kim loại chuyển tiếp"),
    (73, "Ta", "Tantalum", "Tantan", 180.95, "Kim loại chuyển tiếp"),
    (74, "W", "Tungsten", "Vonfram", 183.84, "Kim loại chuyển tiếp"),
    (75, "Re", "Rhenium", "Reni", 186.21, "Kim loại chuyển tiếp"),
    (76, "Os", "Osmium", "Osimi", 190.23, "Kim loại chuyển tiếp"),
    (77, "Ir", "Iridium", "Iriđi", 192.22, "Kim loại chuyển tiếp"),
    (78, "Pt", "Platinum", "Bạch kim", 195.08, "Kim loại chuyển tiếp"),
    (79, "Au", "Gold", "Vàng", 196.97, "Kim loại chuyển tiếp"),
    (80, "Hg", "Mercury", "Thủy ngân", 200.59, "Kim loại chuyển tiếp"),
    (81, "Tl", "Thallium", "Tali", 204.38, "Kim loại sau chuyển tiếp"),
    (82, "Pb", "Lead", "Chì", 207.2, "Kim loại sau chuyển tiếp"),
    (83, "Bi", "Bismuth", "Bitmut", 208.98, "Kim loại sau chuyển tiếp"),
    (84, "Po", "Polonium", "Poloni", 209.0, "Á kim"),
    (85, "At", "Astatine", "Astatin", 210.0, "Halogen"),
    (86, "Rn", "Radon", "Rađon", 222.0, "Khí hiếm"),
    (87, "Fr", "Francium", "Franxi", 223.0, "Kim loại kiềm"),
    (88, "Ra", "Radium", "Rađi", 226.0, "Kim loại kiềm thổ"),
    (89, "Ac", "Actinium", "Actini", 227.0, "Họ Actini"),
    (90, "Th", "Thorium", "Thori", 232.04, "Họ Actini"),
    (91, "Pa", "Protactinium", "Protactini", 231.04, "Họ Actini"),
    (92, "U", "Uranium", "Urani", 238.03, "Họ Actini"),
    (93, "Np", "Neptunium", "Neptuni", 237.0, "Họ Actini"),
    (94, "Pu", "Plutonium", "Plutoni", 244.0, "Họ Actini"),
    (95, "Am", "Americium", "Amerixi", 243.0, "Họ Actini"),
    (96, "Cm", "Curium", "Curi", 247.0, "Họ Actini"),
    (97, "Bk", "Berkelium", "Beckeli", 247.0, "Họ Actini"),
    (98, "Cf", "Californium", "Califoni", 251.0, "Họ Actini"),
    (99, "Es", "Einsteinium", "Ensteni", 252.0, "Họ Actini"),
    (100, "Fm", "Fermium", "Fecmi", 257.0, "Họ Actini"),
    (101, "Md", "Mendelevium", "Menđelevi", 258.0, "Họ Actini"),
    (102, "No", "Nobelium", "Nobeli", 259.0, "Họ Actini"),
    (103, "Lr", "Lawrencium", "Lorenxi", 266.0, "Họ Actini"),
    (104, "Rf", "Rutherfordium", "Rơdơfođi", 267.0, "Kim loại chuyển tiếp"),
    (105, "Db", "Dubnium", "Đubni", 268.0, "Kim loại chuyển tiếp"),
    (106, "Sg", "Seaborgium", "Siboogi", 269.0, "Kim loại chuyển tiếp"),
    (107, "Bh", "Bohrium", "Bori", 270.0, "Kim loại chuyển tiếp"),
    (108, "Hs", "Hassium", "Hassi", 277.0, "Kim loại chuyển tiếp"),
    (109, "Mt", "Meitnerium", "Meitneri", 278.0, "Kim loại chuyển tiếp"),
    (110, "Ds", "Darmstadtium", "Đamstati", 281.0, "Kim loại chuyển tiếp"),
    (111, "Rg", "Roentgenium", "Rơngheni", 282.0, "Kim loại chuyển tiếp"),
    (112, "Cn", "Copernicium", "Copernixi", 285.0, "Kim loại chuyển tiếp"),
    (113, "Nh", "Nihonium", "Nihoni", 286.0, "Kim loại sau chuyển tiếp"),
    (114, "Fl", "Flerovium", "Flerovi", 289.0, "Kim loại sau chuyển tiếp"),
    (115, "Mc", "Moscovium", "Moscovi", 290.0, "Kim loại sau chuyển tiếp"),
    (116, "Lv", "Livermorium", "Livemori", 293.0, "Kim loại sau chuyển tiếp"),
    (117, "Ts", "Tennessine", "Tennessin", 294.0, "Halogen"),
    (118, "Og", "Oganesson", "Oganeson", 294.0, "Khí hiếm"),
]

ELEMENTS_BY_Z: Dict[int, dict] = {}
ELEMENTS_BY_SYM: Dict[str, dict] = {}
ELEMENTS_BY_NAME: Dict[str, dict] = {}

for _z, _sym, _en, _vi, _mass, _grp in _ELEMENTS_RAW:
    _rec = {"z": _z, "symbol": _sym, "en": _en, "vi": _vi, "mass": _mass, "group": _grp}
    ELEMENTS_BY_Z[_z] = _rec
    ELEMENTS_BY_SYM[_sym] = _rec
    ELEMENTS_BY_NAME[strip_accents(_en.lower())] = _rec
    ELEMENTS_BY_NAME[strip_accents(_vi.lower())] = _rec

# Extra common Vietnamese/English spelling aliases
for _al, _sym_ref in [
    ("hydro", "H"), ("oxy", "O"), ("oxygen", "O"), ("photpho", "P"), ("luu huynh", "S"),
    ("carbon", "C"), ("sat", "Fe"), ("dong", "Cu"), ("vang", "Au"), ("bac", "Ag"),
    ("nhom", "Al"), ("kem", "Zn"), ("chi", "Pb"), ("thuy ngan", "Hg"), ("bach kim", "Pt"),
    ("aluminium", "Al"), ("wolfram", "W"), ("natrium", "Na"), ("kalium", "K"),
]:
    if _sym_ref in ELEMENTS_BY_SYM:
        ELEMENTS_BY_NAME[_al] = ELEMENTS_BY_SYM[_sym_ref]


# ==============================================================================
# 2. BẢNG MÃ MÀU ĐIỆN TRỞ & GIÁ TRỊ CHUẨN E24
# ==============================================================================
_RESISTOR_COLORS: List[Tuple[Tuple[str, ...], str, Optional[int], Optional[float], Optional[str]]] = [
    (("nhu vang", "vang kim", "gold"), "Vàng kim", None, 0.1, "±5%"),
    (("nhu bac", "bac", "silver"), "Bạc", None, 0.01, "±10%"),
    (("xanh la cay", "xanh la", "xanh luc", "luc", "green"), "Xanh lá", 5, 1e5, "±0.5%"),
    (("xanh duong", "xanh lam", "xanh bien", "lam", "blue"), "Xanh dương", 6, 1e6, "±0.25%"),
    (("den", "black"), "Đen", 0, 1.0, None),
    (("nau", "brown"), "Nâu", 1, 10.0, "±1%"),
    (("do", "red"), "Đỏ", 2, 100.0, "±2%"),
    (("cam", "orange"), "Cam", 3, 1e3, None),
    (("vang", "yellow"), "Vàng", 4, 1e4, None),
    (("tim", "violet", "purple"), "Tím", 7, 1e7, "±0.1%"),
    (("xam", "ghi", "gray", "grey"), "Xám", 8, 1e8, "±0.05%"),
    (("trang", "white"), "Trắng", 9, 1e9, None),
]

_E24_BASE = [
    1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
    3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1,
]


# ==============================================================================
# 3. BẢNG MÃ MORSE QUỐC TẾ
# ==============================================================================
MORSE_ENCODE: Dict[str, str] = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.",
    "G": "--.", "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..",
    "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.",
    "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
}
MORSE_DECODE: Dict[str, str] = {v: k for k, v in MORSE_ENCODE.items()}


class StemAndRoboticsEngine:
    """Bộ giải toán Khoa học, Hóa học, Điện tử, Động học Robot Vi sai, Đại số tuyến tính & Mã hóa."""

    # ------------------------------------------------------------------
    # A. Chemical Formula Parser & Periodic Table
    # ------------------------------------------------------------------
    @staticmethod
    def parse_chemical_formula(formula: str) -> Optional[Dict[str, int]]:
        """Phân tích công thức hóa học (hỗ trợ ngoặc lồng như Ca(OH)2, Al2(SO4)3 và ngậm nước CuSO4.5H2O)."""
        f = str(formula or "").strip()
        if not f or len(f) > 80:
            return None
        # Must contain only element letters, digits, parens/brackets, dot
        if not re.fullmatch(r"[A-Za-z0-9()\[\].·]+", f):
            return None
        if not re.search(r"[A-Z]", f):
            return None

        total_counts: Dict[str, int] = {}
        parts = re.split(r"[.·]", f)
        for part in parts:
            if not part:
                return None
            m_lead = re.match(r"^(\d+)(.+)$", part)
            part_mult = int(m_lead.group(1)) if m_lead else 1
            body = m_lead.group(2) if m_lead else part
            if part_mult < 1 or part_mult > 100:
                return None

            tokens = re.findall(r"[A-Z][a-z]?|\d+|[()\[\]]", body)
            if "".join(tokens) != body:
                return None

            stack: List[Dict[str, int]] = [{}]
            idx = 0
            while idx < len(tokens):
                tok = tokens[idx]
                if tok in ("(", "["):
                    if len(stack) > 8:
                        return None
                    stack.append({})
                    idx += 1
                elif tok in (")", "]"):
                    if len(stack) <= 1:
                        return None
                    group = stack.pop()
                    idx += 1
                    mult = 1
                    if idx < len(tokens) and tokens[idx].isdigit():
                        mult = int(tokens[idx])
                        idx += 1
                    if mult < 1 or mult > 200:
                        return None
                    for el, cnt in group.items():
                        stack[-1][el] = stack[-1].get(el, 0) + cnt * mult
                elif tok[0].isupper():
                    if tok not in ELEMENTS_BY_SYM:
                        return None
                    idx += 1
                    mult = 1
                    if idx < len(tokens) and tokens[idx].isdigit():
                        mult = int(tokens[idx])
                        idx += 1
                    if mult < 1 or mult > 500:
                        return None
                    stack[-1][tok] = stack[-1].get(tok, 0) + mult
                else:
                    return None
            if len(stack) != 1:
                return None
            for el, cnt in stack[0].items():
                total_counts[el] = total_counts.get(el, 0) + cnt * part_mult

        return total_counts or None

    @classmethod
    def _try_chemistry(cls, raw: str, lower_no: str, lang: str) -> Optional[dict]:
        # 1) Chemical Molar Mass calculation
        if any(k in lower_no for k in (
            "phan tu khoi", "khoi luong mol", "molar mass", "molecular weight", "molecular mass",
            "tinh m cua", "khoi luong phan tu",
        )):
            # Extract candidate chemical formula from original case string (preserve Ca, Fe, H2SO4!)
            candidates = re.findall(r"\b(?:[A-Z][a-z]?\d*|\([A-Za-z0-9()]+\)\d*)+(?:[.·]\d*[A-Za-z0-9()]+)?\b", raw)
            # Filter out ordinary words like "M", "H", "I", "O" unless no multi-char formula exists
            best_formula = None
            best_counts = None
            for cand in sorted(candidates, key=len, reverse=True):
                if cand in ("M", "A", "I"):
                    continue
                parsed = cls.parse_chemical_formula(cand)
                if parsed is not None:
                    best_formula = cand
                    best_counts = parsed
                    break
            if best_formula and best_counts:
                total_mass = sum(ELEMENTS_BY_SYM[el]["mass"] * cnt for el, cnt in best_counts.items())
                comp_parts = [
                    f"{el}×{cnt} ({(ELEMENTS_BY_SYM[el]['mass'] * cnt / total_mass * 100):.1f}%)"
                    for el, cnt in best_counts.items()
                ]
                comp_str = ", ".join(comp_parts)
                if lang == "en":
                    reply = f"Molar mass of {best_formula} is {total_mass:.3f} g/mol. Composition: {comp_str}."
                else:
                    reply = f"Phân tử khối (khối lượng mol) của {best_formula} là {total_mass:.3f} g/mol. Thành phần: {comp_str}."
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "stem_molar_mass",
                    "source": "stem_robotics_engine",
                    "action": {
                        "type": "STEM_CARD",
                        "tool": "molar_mass_calculator",
                        "source": "stem_robotics_engine",
                        "formula": best_formula,
                        "molar_mass": round(total_mass, 4),
                        "composition": best_counts,
                    },
                }

        # 2) Periodic Table Lookup (by atomic number Z, symbol, or name)
        if any(k in lower_no for k in (
            "nguyen to", "bang tuan hoan", "periodic table", "atomic number", "so hieu nguyen tu",
            "nguyen tu khoi", "ky hieu hoa hoc",
        )):
            rec = None
            m_z = re.search(r"\b(?:so\s+hieu|so|z\s*=|atomic\s+number)\s*(\d{1,3})\b", lower_no)
            if m_z:
                rec = ELEMENTS_BY_Z.get(int(m_z.group(1)))
            if not rec:
                # Check exact symbol in original text (case-sensitive 1-2 letter element)
                for sym_cand in re.findall(r"\b([A-Z][a-z]?)\b", raw):
                    if sym_cand in ELEMENTS_BY_SYM and sym_cand not in ("I", "C", "N", "O", "H", "P", "S", "K", "B", "F", "U", "W", "V", "Y"):
                        rec = ELEMENTS_BY_SYM[sym_cand]
                        break
                if not rec:
                    for sym_cand in re.findall(r"\b([A-Z])\b", raw):
                        if sym_cand in ELEMENTS_BY_SYM and sym_cand != "I":
                            rec = ELEMENTS_BY_SYM[sym_cand]
                            break
            if not rec:
                for name_key in sorted(ELEMENTS_BY_NAME.keys(), key=len, reverse=True):
                    if len(name_key) >= 3 and re.search(rf"\b{re.escape(name_key)}\b", lower_no):
                        rec = ELEMENTS_BY_NAME[name_key]
                        break
            if rec:
                if lang == "en":
                    reply = (
                        f"Element #{rec['z']}: {rec['en']} ({rec['symbol']}) — "
                        f"Atomic mass: {rec['mass']} u, Group: {rec['group']}."
                    )
                else:
                    reply = (
                        f"Nguyên tố số {rec['z']}: {rec['vi']} ({rec['en']}, ký hiệu {rec['symbol']}) — "
                        f"Nguyên tử khối: {rec['mass']} u, Nhóm: {rec['group']}."
                    )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "stem_periodic_element",
                    "source": "stem_robotics_engine",
                    "action": {
                        "type": "STEM_CARD",
                        "tool": "periodic_table",
                        "source": "stem_robotics_engine",
                        **rec,
                    },
                }
        return None

    # ------------------------------------------------------------------
    # B. Electronics & Robotics Hardware Calculators
    # ------------------------------------------------------------------
    @staticmethod
    def _format_ohms(ohms: float) -> str:
        if ohms >= 1e6:
            return f"{ohms / 1e6:g} MΩ"
        if ohms >= 1e3:
            return f"{ohms / 1e3:g} kΩ"
        return f"{ohms:g} Ω"

    @classmethod
    def _nearest_e24(cls, r_ohms: float) -> float:
        if r_ohms <= 0:
            return 10.0
        exp = math.floor(math.log10(r_ohms))
        decade = 10 ** exp
        for val in _E24_BASE:
            cand = val * decade
            if cand >= r_ohms * 0.999:
                return round(cand, 2)
        return round(_E24_BASE[0] * (10 ** (exp + 1)), 2)

    @classmethod
    def _try_electronics_and_robotics(cls, raw: str, lower_no: str, lang: str) -> Optional[dict]:
        # 1) 4-Band Resistor Color Code Decoder
        if any(k in lower_no for k in ("ma mau dien tro", "vach mau dien tro", "mau dien tro", "resistor color", "resistor code")):
            # Scan colors in exact textual order
            found: List[Tuple[int, str, Optional[int], Optional[float], Optional[str]]] = []
            masked = lower_no
            for aliases, vi_name, digit, mult, tol in _RESISTOR_COLORS:
                for al in aliases:
                    for m in re.finditer(rf"\b{re.escape(al)}\b", masked):
                        found.append((m.start(), vi_name, digit, mult, tol))
                        masked = masked[:m.start()] + (" " * (m.end() - m.start())) + masked[m.end():]
            found.sort(key=lambda x: x[0])
            if len(found) >= 3:
                b1, b2, b3 = found[0], found[1], found[2]
                b4 = found[3] if len(found) >= 4 else None
                if b1[2] is not None and b2[2] is not None and b3[3] is not None:
                    ohms = (b1[2] * 10 + b2[2]) * b3[3]
                    tol_str = (b4[4] if (b4 and b4[4]) else "±20%")
                    ohm_txt = cls._format_ohms(ohms)
                    band_names = " - ".join(x[1] for x in found[:4])
                    if lang == "en":
                        reply = f"Resistor color code ({band_names}): {ohm_txt} {tol_str}."
                    else:
                        reply = f"Giải mã điện trở ({band_names}): giá trị {ohm_txt}, sai số {tol_str} bạn nhé!"
                    return {
                        "text": reply,
                        "expression": "PRAISING",
                        "intent": "stem_resistor_color",
                        "source": "stem_robotics_engine",
                        "action": {
                            "type": "STEM_CARD",
                            "tool": "resistor_color_decoder",
                            "source": "stem_robotics_engine",
                            "ohms": ohms,
                            "formatted": ohm_txt,
                            "tolerance": tol_str,
                        },
                    }

        # 2) LED Current-Limiting Resistor Calculator
        if "led" in lower_no and any(k in lower_no for k in ("dien tro", "han dong", "resistor")):
            m_vs = re.search(r"(\d+(?:\.\d+)?)\s*v\b", lower_no)
            m_ma = re.search(r"(\d+(?:\.\d+)?)\s*ma\b", lower_no)
            if m_vs and m_ma:
                vs = float(m_vs.group(1))
                ima = float(m_ma.group(1))
                # Optional Vf: look for second voltage or "ap roi Xv"
                all_v = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*v\b", lower_no)]
                vf = all_v[1] if len(all_v) >= 2 and all_v[1] < vs else 2.0
                if vs > vf and 0.5 <= ima <= 2000:
                    i_amp = ima / 1000.0
                    r_exact = (vs - vf) / i_amp
                    r_e24 = cls._nearest_e24(r_exact)
                    p_mw = (i_amp ** 2) * r_e24 * 1000.0
                    watt_rec = "1/4W (0.25W)" if p_mw < 125 else ("1/2W (0.5W)" if p_mw < 300 else "1W+")
                    if lang == "en":
                        reply = (
                            f"For Vs={vs:g}V, LED Vf={vf:g}V, I={ima:g}mA: exact R = {r_exact:.1f} Ω. "
                            f"Recommended standard E24 resistor: {cls._format_ohms(r_e24)} ({watt_rec}, dissipating {p_mw:.1f} mW)."
                        )
                    else:
                        reply = (
                            f"Với nguồn {vs:g}V, áp rơi LED {vf:g}V, dòng {ima:g}mA: điện trở lý thuyết R = {r_exact:.1f} Ω. "
                            f"Gợi ý chọn điện trở chuẩn E24: {cls._format_ohms(r_e24)} công suất {watt_rec} (tiêu tán {p_mw:.1f} mW)."
                        )
                    return {
                        "text": reply,
                        "expression": "PRAISING",
                        "intent": "stem_led_resistor",
                        "source": "stem_robotics_engine",
                        "action": {
                            "type": "STEM_CARD",
                            "tool": "led_resistor_calculator",
                            "source": "stem_robotics_engine",
                            "r_exact_ohm": round(r_exact, 2),
                            "r_e24_ohm": r_e24,
                            "power_mw": round(p_mw, 2),
                        },
                    }

        # 3) Battery Wh & Runtime Calculator
        if any(k in lower_no for k in ("pin", "acquy", "ac quy", "battery")) and any(k in lower_no for k in ("mah", "ah")):
            m_v = re.search(r"(\d+(?:\.\d+)?)\s*v\b", lower_no)
            m_mah = re.search(r"(\d+(?:\.\d+)?)\s*mah\b", lower_no)
            m_ah = re.search(r"(\d+(?:\.\d+)?)\s*ah\b", lower_no)
            m_w = re.search(r"(\d+(?:\.\d+)?)\s*w\b", lower_no)
            m_a = re.search(r"(\d+(?:\.\d+)?)\s*a\b", lower_no)
            if m_v and (m_mah or m_ah):
                volts = float(m_v.group(1))
                ah = (float(m_mah.group(1)) / 1000.0) if m_mah else float(m_ah.group(1))
                wh = volts * ah
                if volts > 0 and ah > 0:
                    load_w = float(m_w.group(1)) if m_w else (volts * float(m_a.group(1)) if m_a else None)
                    if load_w and load_w > 0:
                        hrs_ideal = wh / load_w
                        hrs_real = hrs_ideal * 0.85
                        if lang == "en":
                            reply = (
                                f"Battery {volts:g}V {ah:g}Ah stores {wh:.1f} Wh. "
                                f"At a {load_w:g}W load: ideal runtime {hrs_ideal:.2f} h, practical runtime (~85% efficiency) ~{hrs_real:.2f} h."
                            )
                        else:
                            reply = (
                                f"Pin {volts:g}V {ah:g}Ah có dung lượng năng lượng {wh:.1f} Wh. "
                                f"Với tải {load_w:g}W: lý thuyết chạy {hrs_ideal:.2f} giờ, thực tế (hiệu suất ~85%) khoảng {hrs_real:.2f} giờ bạn nhé!"
                            )
                    else:
                        reply = (
                            f"Battery {volts:g}V {ah:g}Ah stores {wh:.1f} Wh of energy."
                            if lang == "en" else
                            f"Pin {volts:g}V {ah:g}Ah có tổng năng lượng là {wh:.1f} Wh bạn nhé!"
                        )
                    return {
                        "text": reply,
                        "expression": "PRAISING",
                        "intent": "stem_battery_runtime",
                        "source": "stem_robotics_engine",
                        "action": {
                            "type": "STEM_CARD",
                            "tool": "battery_runtime_calculator",
                            "source": "stem_robotics_engine",
                            "wh": round(wh, 2),
                            "volts": volts,
                            "ah": round(ah, 3),
                        },
                    }

        # 4) Differential-Drive Robot Kinematics Calculator (v, w, r, L -> v_left, v_right, RPM)
        if any(k in lower_no for k in ("dong hoc robot", "vi sai", "differential drive", "van toc banh", "wheel rpm")):
            m_v = re.search(r"\bv\s*=\s*([+\-]?\d+(?:\.\d+)?)", lower_no)
            m_w = re.search(r"\b(?:w|omega)\s*=\s*([+\-]?\d+(?:\.\d+)?)", lower_no)
            if m_v or m_w:
                v_lin = float(m_v.group(1)) if m_v else 0.0
                w_ang = float(m_w.group(1)) if m_w else 0.0
                m_r = re.search(r"\b(?:r|ban\s+kinh\s*(?:banh)?)\s*=?\s*(\d+(?:\.\d+)?)", lower_no)
                m_l = re.search(r"\b(?:l|khoang\s+cach\s*(?:banh)?|wheelbase)\s*=?\s*(\d+(?:\.\d+)?)", lower_no)
                r_m = float(m_r.group(1)) if m_r and float(m_r.group(1)) > 0 else 0.033
                l_m = float(m_l.group(1)) if m_l and float(m_l.group(1)) > 0 else 0.160
                v_l = v_lin - (w_ang * l_m / 2.0)
                v_r = v_lin + (w_ang * l_m / 2.0)
                rpm_l = (v_l / (2.0 * math.pi * r_m)) * 60.0
                rpm_r = (v_r / (2.0 * math.pi * r_m)) * 60.0
                if lang == "en":
                    reply = (
                        f"Diff-Drive Kinematics (r={r_m:g}m, L={l_m:g}m, v={v_lin:g} m/s, ω={w_ang:g} rad/s): "
                        f"v_left = {v_l:.3f} m/s ({rpm_l:.1f} RPM), v_right = {v_r:.3f} m/s ({rpm_r:.1f} RPM)."
                    )
                else:
                    reply = (
                        f"Động học Robot vi sai (r={r_m:g}m, L={l_m:g}m, v={v_lin:g} m/s, ω={w_ang:g} rad/s): "
                        f"bánh trái vL = {v_l:.3f} m/s ({rpm_l:.1f} RPM), bánh phải vR = {v_r:.3f} m/s ({rpm_r:.1f} RPM)."
                    )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "stem_diff_drive_kinematics",
                    "source": "stem_robotics_engine",
                    "action": {
                        "type": "STEM_CARD",
                        "tool": "diff_drive_kinematics",
                        "source": "stem_robotics_engine",
                        "v_left": round(v_l, 4),
                        "v_right": round(v_r, 4),
                        "rpm_left": round(rpm_l, 2),
                        "rpm_right": round(rpm_r, 2),
                    },
                }

        return None

    # ------------------------------------------------------------------
    # C. Linear Algebra: 2x2/3x3 Determinant & Vector Dot/Cross Product
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_num_list(s: str) -> Optional[List[float]]:
        nums = re.findall(r"[+\-]?\d+(?:\.\d+)?", s)
        if not nums:
            return None
        return [float(x) for x in nums]

    @classmethod
    def _try_linear_algebra(cls, raw: str, lower_no: str, lang: str) -> Optional[dict]:
        # 1) Matrix Determinant (2x2 or 3x3)
        if any(k in lower_no for k in ("dinh thuc", "determinant", "det ")):
            row_strs = re.findall(r"\[([+\-0-9.,\s]+)\]", raw)
            rows = [cls._parse_num_list(r) for r in row_strs]
            rows = [r for r in rows if r]
            if len(rows) == 2 and all(len(r) == 2 for r in rows):
                a, b = rows[0]
                c, d = rows[1]
                det = a * d - b * c
                inv_note = "khả nghịch" if abs(det) > 1e-12 else "suy biến (không khả nghịch)"
                reply = (
                    f"Determinant of 2x2 matrix = {det:g} ({'invertible' if abs(det) > 1e-12 else 'singular'})."
                    if lang == "en" else
                    f"Định thức ma trận 2×2 là det(A) = {det:g} (ma trận {inv_note}) bạn nhé!"
                )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "stem_matrix_det",
                    "source": "stem_robotics_engine",
                    "action": {"type": "STEM_CARD", "tool": "matrix_determinant", "source": "stem_robotics_engine", "det": round(det, 6)},
                }
            if len(rows) == 3 and all(len(r) == 3 for r in rows):
                m = rows
                det = (
                    m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
                    - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                    + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
                )
                inv_note = "khả nghịch" if abs(det) > 1e-12 else "suy biến (không khả nghịch)"
                reply = (
                    f"Determinant of 3x3 matrix = {det:g} ({'invertible' if abs(det) > 1e-12 else 'singular'})."
                    if lang == "en" else
                    f"Định thức ma trận 3×3 là det(A) = {det:g} (ma trận {inv_note}) bạn nhé!"
                )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "stem_matrix_det",
                    "source": "stem_robotics_engine",
                    "action": {"type": "STEM_CARD", "tool": "matrix_determinant", "source": "stem_robotics_engine", "det": round(det, 6)},
                }

        # 2) Vector Dot Product / Cross Product
        if any(k in lower_no for k in ("tich vo huong", "tich co huong", "dot product", "cross product", "goc giua hai vector", "goc giua 2 vector")):
            vecs = re.findall(r"[\[\(]([+\-0-9.,\s]+)[\]\)]", raw)
            parsed_v = [cls._parse_num_list(v) for v in vecs]
            parsed_v = [v for v in parsed_v if v]
            if len(parsed_v) == 2 and len(parsed_v[0]) == len(parsed_v[1]) and 2 <= len(parsed_v[0]) <= 6:
                u, v = parsed_v[0], parsed_v[1]
                dot = sum(a * b for a, b in zip(u, v))
                mag_u = math.sqrt(sum(a * a for a in u))
                mag_v = math.sqrt(sum(b * b for b in v))
                angle_deg = None
                if mag_u > 1e-12 and mag_v > 1e-12:
                    cos_t = max(-1.0, min(1.0, dot / (mag_u * mag_v)))
                    angle_deg = math.degrees(math.acos(cos_t))

                if any(k in lower_no for k in ("tich co huong", "cross product")) and len(u) == 3:
                    cx = u[1] * v[2] - u[2] * v[1]
                    cy = u[2] * v[0] - u[0] * v[2]
                    cz = u[0] * v[1] - u[1] * v[0]
                    cross = [round(cx, 4), round(cy, 4), round(cz, 4)]
                    reply = (
                        f"Cross product u × v = {cross} (|u × v| = {math.sqrt(cx*cx + cy*cy + cz*cz):.4g})."
                        if lang == "en" else
                        f"Tích có hướng u × v = {cross} (độ lớn = {math.sqrt(cx*cx + cy*cy + cz*cz):.4g}) bạn nhé!"
                    )
                    return {
                        "text": reply,
                        "expression": "PRAISING",
                        "intent": "stem_vector_cross",
                        "source": "stem_robotics_engine",
                        "action": {"type": "STEM_CARD", "tool": "vector_algebra", "source": "stem_robotics_engine", "cross": cross, "dot": round(dot, 4)},
                    }

                ang_txt = f", góc giữa 2 vector ≈ {angle_deg:.2f}°" if angle_deg is not None else ""
                ang_en = f", angle ≈ {angle_deg:.2f}°" if angle_deg is not None else ""
                reply = (
                    f"Dot product u · v = {dot:g} (|u|={mag_u:.3g}, |v|={mag_v:.3g}{ang_en})."
                    if lang == "en" else
                    f"Tích vô hướng u · v = {dot:g} (|u|={mag_u:.3g}, |v|={mag_v:.3g}{ang_txt}) bạn nhé!"
                )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "stem_vector_dot",
                    "source": "stem_robotics_engine",
                    "action": {"type": "STEM_CARD", "tool": "vector_algebra", "source": "stem_robotics_engine", "dot": round(dot, 4), "angle_deg": round(angle_deg, 2) if angle_deg is not None else None},
                }

        return None

    # ------------------------------------------------------------------
    # D. International Morse Code & ASCII Lookup
    # ------------------------------------------------------------------
    @classmethod
    def _try_morse_and_ascii(cls, raw: str, lower_no: str, lang: str) -> Optional[dict]:
        # 1) Morse Decode / Encode
        if "morse" in lower_no:
            m_colon = re.search(r"[:：]\s*(.+)$", raw)
            payload = (m_colon.group(1).strip() if m_colon else "").strip("\"'")
            if not payload:
                m_q = re.search(r"['\"]([^'\"]{1,120})['\"]", raw)
                payload = m_q.group(1).strip() if m_q else ""
            if payload:
                is_decode = any(k in lower_no for k in ("giai ma", "decode", "dich ma")) or bool(re.fullmatch(r"[.\-\s/]+", payload))
                if is_decode:
                    words = []
                    for w in re.split(r"\s*/\s*|\s{2,}", payload.strip()):
                        letters = [MORSE_DECODE.get(sym, "?") for sym in w.strip().split() if sym]
                        if letters:
                            words.append("".join(letters))
                    decoded = " ".join(words)
                    if decoded:
                        reply = (
                            f"Morse decoded: \"{decoded}\"."
                            if lang == "en" else
                            f"Giải mã Morse \"{payload}\" -> \"{decoded}\" bạn nhé!"
                        )
                        return {
                            "text": reply,
                            "expression": "PRAISING",
                            "intent": "stem_morse_decode",
                            "source": "stem_robotics_engine",
                            "action": {"type": "STEM_CARD", "tool": "morse_codec", "source": "stem_robotics_engine", "decoded": decoded},
                        }
                else:
                    clean_up = strip_accents(payload).upper()
                    encoded_words = []
                    for w in clean_up.split():
                        m_letters = [MORSE_ENCODE[ch] for ch in w if ch in MORSE_ENCODE]
                        if m_letters:
                            encoded_words.append(" ".join(m_letters))
                    encoded = " / ".join(encoded_words)
                    if encoded:
                        reply = (
                            f"Morse code for \"{payload}\": {encoded}"
                            if lang == "en" else
                            f"Mã Morse của \"{payload}\" là: {encoded}"
                        )
                        return {
                            "text": reply,
                            "expression": "PRAISING",
                            "intent": "stem_morse_encode",
                            "source": "stem_robotics_engine",
                            "action": {"type": "STEM_CARD", "tool": "morse_codec", "source": "stem_robotics_engine", "encoded": encoded},
                        }

        # 2) ASCII Code Lookup
        if "ascii" in lower_no:
            m_num = re.search(r"\b(?:ma\s+ascii|ascii)\s*(?:cua|so|code|of)?\s*(\d{1,3})\b", lower_no)
            if m_num:
                code = int(m_num.group(1))
                if 32 <= code <= 126:
                    ch = chr(code)
                    reply = (
                        f"ASCII {code} (0x{code:02X}, 0b{code:08b}) is character '{ch}'."
                        if lang == "en" else
                        f"Mã ASCII {code} (Hex 0x{code:02X}, nhị phân {code:08b}) là ký tự '{ch}' bạn nhé!"
                    )
                    return {
                        "text": reply,
                        "expression": "PRAISING",
                        "intent": "stem_ascii_lookup",
                        "source": "stem_robotics_engine",
                        "action": {"type": "STEM_CARD", "tool": "ascii_table", "source": "stem_robotics_engine", "code": code, "char": ch},
                    }
            m_ch = re.search(r"(?:chữ|chu|ký\s+tự|ky\s+tu|character|char|of|của|cua)\s*['\"]?([A-Za-z0-9!@#$%^&*()_+\-=\[\]{};:,.<>/?])['\"]?(?:\s|$|\?)", raw, re.IGNORECASE)
            if m_ch:
                ch = m_ch.group(1)
                code = ord(ch)
                reply = (
                    f"Character '{ch}' has ASCII code {code} (Hex 0x{code:02X}, Binary 0b{code:08b})."
                    if lang == "en" else
                    f"Ký tự '{ch}' có mã ASCII là {code} (Hex 0x{code:02X}, nhị phân {code:08b}) bạn nhé!"
                )
                return {
                    "text": reply,
                    "expression": "PRAISING",
                    "intent": "stem_ascii_lookup",
                    "source": "stem_robotics_engine",
                    "action": {"type": "STEM_CARD", "tool": "ascii_table", "source": "stem_robotics_engine", "code": code, "char": ch},
                }

        return None

    @classmethod
    def can_handle(cls, user_text: str) -> bool:
        return cls.resolve(user_text, target_lang="vi") is not None

    @classmethod
    def resolve(cls, user_text: str, target_lang: str = "vi") -> Optional[dict]:
        raw = str(user_text or "").strip()[:MAX_STEM_INPUT_LEN]
        if not raw:
            return None
        lower_no = strip_accents(raw.lower())
        lang = (target_lang or "vi").strip().lower()[:2]

        for fn in (
            cls._try_chemistry,
            cls._try_electronics_and_robotics,
            cls._try_linear_algebra,
            cls._try_morse_and_ascii,
        ):
            res = fn(raw, lower_no, lang)
            if res is not None:
                return res
        return None
