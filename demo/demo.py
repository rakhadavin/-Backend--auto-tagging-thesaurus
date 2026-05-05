import os
import json
import time
import re
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()

THESAURUS = [
    {"canonical": "Land Freight", "synonyms": ["road transport", "trucking", "darat", "angkut truk", "pengiriman darat", "ground shipping", "truk container"]},
    {"canonical": "Sea Freight", "synonyms": ["shipping", "ocean freight", "maritime", "kapal laut", "kargo laut", "vessel transport", "pelayaran"]},
    {"canonical": "Air Freight", "synonyms": ["air cargo", "airline freight", "udara", "angkut udara", "express delivery", "kargo udara"]},
    {"canonical": "Warehousing", "synonyms": ["storage", "gudang", "penyimpanan", "inventory management", "fulfillment center", "pergudangan"]},
    {"canonical": "Human Resources", "synonyms": ["HR", "SDM", "sumber daya manusia", "personnel", "staffing", "recruitment", "rekrutmen", "penggajian"]},
    {"canonical": "IT & Technology", "synonyms": ["information technology", "teknologi informasi", "software", "hardware", "perangkat lunak", "server", "database", "lisensi"]},
    {"canonical": "Medical Supplies", "synonyms": ["alat kesehatan", "medis", "pharmaceutical", "healthcare", "obat-obatan", "farmasi", "surgical", "clinic"]},
    {"canonical": "Office Supplies", "synonyms": ["alat tulis", "ATK", "stationery", "office materials", "perlengkapan kantor"]},
    {"canonical": "Construction & Maintenance", "synonyms": ["konstruksi", "bangunan", "renovasi", "perbaikan", "maintenance", "repair", "material bangunan"]},
    {"canonical": "Food & Beverage", "synonyms": ["makanan", "minuman", "catering", "food", "beverage", "konsumsi", "bahan makanan", "sembako"]},
]

DUMMY_DOCUMENTS = [
    {
        "id": "DOC-001",
        "title": "Logistics Invoice - Land Transport",
        "text": """
        INVOICE #INV-2024-0912
        Vendor: PT Maju Bersama Logistik
        Date: 15 Oktober 2024

        Description:
        Pengiriman barang via darat dari Jakarta ke Surabaya.
        Termasuk biaya pengemasan, asuransi kargo, dan jasa angkut
        truk container 40ft. Total berat muatan: 12.500 kg.
        Estimasi waktu pengiriman: 2-3 hari kerja.

        Subtotal: Rp 8.500.000
        PPN 11%: Rp 935.000
        Total: Rp 9.435.000
        """,
        "expected": "Land Freight"
    },
    {
        "id": "DOC-002",
        "title": "HR Department Memo",
        "text": """
        MEMO INTERNAL
        Dari: Divisi SDM (Sumber Daya Manusia)
        Perihal: Rekrutmen Karyawan Baru Q1 2025
        Tanggal: 20 Oktober 2024

        Kami membuka posisi untuk staf baru di departemen HR.
        Proses seleksi meliputi screening CV, wawancara, dan psikotes.
        Penggajian disesuaikan dengan grade jabatan masing-masing.
        Pendaftaran dibuka hingga 30 November 2024.

        Lampiran: Form Rekrutmen, Job Description
        """,
        "expected": "Human Resources"
    },
    {
        "id": "DOC-003",
        "title": "IT Purchase Order",
        "text": """
        PURCHASE ORDER #PO-IT-2890
        Department: Information Technology
        Date: 18 Oktober 2024

        Items:
        1. Lisensi Software Enterprise (Microsoft 365) - 50 users
        2. Server Hardware Upgrade - RAM 128GB
        3. Database Management System License
        4. Antivirus Enterprise Edition - 1 year
        5. Network Switch 48-port

        Total: USD 12,500
        Vendor: PT Solusi Teknologi Informasi
        """,
        "expected": "IT & Technology"
    },
    {
        "id": "DOC-004",
        "title": "Medical Supply Requisition",
        "text": """
        REQUISITION FORM - Medical Procurement
        Clinic: RS Harapan Sehat
        Date: 22 Oktober 2024

        Items requested:
        - Surgical gloves (sterile) - 500 boxes
        - Disposable syringes 5ml - 1000 pcs
        - Alcohol swabs - 2000 pcs
        - Pulse oximeter units - 10 units
        - Alat kesehatan monitoring ICU

        Vendor: PT Farma Sejahtera
        Urgency: HIGH - monthly restocking
        """,
        "expected": "Medical Supplies"
    },
    {
        "id": "DOC-005",
        "title": "Warehouse Storage Agreement",
        "text": """
        PERJANJIAN SEWA GUDANG
        No: PKS/WH/2024/089

        Pihak Pertama: PT Gudang Sejahtera Indonesia
        Pihak Kedua: PT Mitra Dagang Nusantara

        Ruang lingkup: Penyewaan fasilitas pergudangan seluas 2.000 m2
        di kawasan industri Cikarang untuk keperluan penyimpanan
        barang dan inventory management. Termasuk layanan fulfillment
        center dan pengelolaan stok barang.

        Masa berlaku: 1 Januari 2025 - 31 Desember 2025
        """,
        "expected": "Warehousing"
    },
    {
        "id": "DOC-006",
        "title": "Sea Cargo Manifest",
        "text": """
        BILL OF LADING / CARGO MANIFEST
        Vessel: MV Nusantara Express
        Voyage: JKT-SGP-001/2024

        Shipper: PT Export Indonesia
        Consignee: Singapore Trading Co.

        Ocean freight dari Pelabuhan Tanjung Priok ke Singapore.
        Kapal laut container 20ft. Kargo laut berupa barang elektronik.
        Vessel transport estimasi 3 hari.

        Gross Weight: 8,500 kg
        Volume: 25 CBM
        """,
        "expected": "Sea Freight"
    },
    {
        "id": "DOC-007",
        "title": "Office Stationery Request",
        "text": """
        FORM PERMINTAAN BARANG
        Departemen: General Affairs
        Tanggal: 25 Oktober 2024

        Permintaan perlengkapan kantor:
        1. Kertas HVS A4 80gr - 50 rim
        2. Alat tulis (pulpen, pensil, spidol) - 10 set
        3. ATK (map, stapler, gunting) - 5 set
        4. Tinta printer hitam & warna - 20 cartridge
        5. Stationery set untuk rapat direksi

        Keperluan: Operasional kantor bulan November 2024
        """,
        "expected": "Office Supplies"
    },
    {
        "id": "DOC-008",
        "title": "Ambiguous Document (should flag for review)",
        "text": """
        NOTA DINAS
        Perihal: Kegiatan Operasional Lapangan

        Mohon persetujuan untuk kegiatan bulan depan.
        Estimasi biaya operasional sebesar Rp 15.000.000.
        Mohon ditindaklanjuti secepatnya.

        Ttd,
        Koordinator Lapangan
        """,
        "expected": "Uncategorized (low confidence expected)"
    },
]


CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"
LINE   = "─" * 60


def thesaurus_scan(text: str):
    lower = text.lower()
    results = []
    for entry in THESAURUS:
        hits = sum(1 for s in entry["synonyms"] if s.lower() in lower)
        if hits > 0:
            results.append((entry["canonical"], hits))
    return sorted(results, key=lambda x: x[1], reverse=True)


def build_prompt(text: str, hint: str = "") -> str:
    thesaurus_ctx = "\n".join(
        f'- "{e["canonical"]}": {", ".join(e["synonyms"][:6])}'
        for e in THESAURUS
    )
    return f"""You are a document categorization engine. Assign the best canonical category.

CANONICAL CATEGORIES:
{thesaurus_ctx}

{f"Thesaurus hint: {hint}" if hint else ""}

DOCUMENT:
{text[:2000]}

Respond ONLY with valid JSON:
{{
  "category": "<canonical name or Uncategorized>",
  "confidence": <integer 0-100>,
  "method": "<exact_thesaurus | semantic_ai | combined>",
  "reasoning": "<1-2 sentences>",
  "alternatives": [
    {{"category": "<name>", "score": <integer 0-100>}},
    {{"category": "<name>", "score": <integer 0-100>}}
  ],
  "flag_for_review": <true or false>
}}"""


def categorize(text: str, confidence_threshold: float = 60.0) -> dict:
    # Step 1: thesaurus scan
    matches = thesaurus_scan(text)
    top = matches[0] if matches else None

    # Step 2: fast path
    if top and top[1] >= 3:
        confidence = min(95.0, top[1] * 20.0 + 40.0)
        return {
            "category": top[0],
            "confidence": round(confidence),
            "method": "exact_thesaurus",
            "reasoning": f"Strong thesaurus match with {top[1]} keyword hits.",
            "alternatives": [{"category": m[0], "score": m[1]*15} for m in matches[1:3]],
            "flag_for_review": confidence < confidence_threshold,
            "thesaurus_hits": top[1],
        }

    # Step 3: AI
    hint = f"'{top[0]}' ({top[1]} hits)" if top else "none"
    prompt = build_prompt(text, hint)

    response = client.models.generate_content(
        model="gemini-3-flash-preview",
        
        contents=prompt,
    )
    raw = response.text.strip()
    raw = re.sub(r"^```json\s*|^```\s*|```$", "", raw, flags=re.MULTILINE).strip()
    data = json.loads(raw)
    data["thesaurus_hits"] = top[1] if top else 0
    return data


def print_result(doc: dict, result: dict, elapsed: float):
    conf = result.get("confidence", 0)
    flag = result.get("flag_for_review", False)
    method = result.get("method", "")
    hits = result.get("thesaurus_hits", 0)

    conf_bar_len = 30
    filled = int(conf / 100 * conf_bar_len)
    conf_color = GREEN if conf >= 75 else YELLOW if conf >= 50 else RED
    bar = conf_color + "█" * filled + DIM + "░" * (conf_bar_len - filled) + RESET

    method_display = {
        "exact_thesaurus": f"{GREEN}Thesaurus{RESET}",
        "semantic_ai":     f"{CYAN}AI Semantic{RESET}",
        "combined":        f"{YELLOW}Combined{RESET}",
    }.get(method, method)

    print(f"\n{BOLD}{doc['id']} — {doc['title']}{RESET}")
    print(LINE)
    print(f"  Category   : {BOLD}{result.get('category', 'N/A')}{RESET}")
    print(f"  Confidence : {bar} {conf_color}{conf}%{RESET}")
    print(f"  Method     : {method_display}  |  Thesaurus hits: {hits}")
    print(f"  Expected   : {DIM}{doc['expected']}{RESET}")

    match = result.get("category", "").lower() == doc["expected"].lower()
    if "uncategorized" in doc["expected"].lower():
        status = f"{YELLOW}⚠  Ambiguous (expected){RESET}"
    elif match:
        status = f"{GREEN}✓  Correct{RESET}"
    else:
        status = f"{RED}✗  Mismatch{RESET}"
    print(f"  Status     : {status}")

    if flag:
        print(f"  {YELLOW}⚠  Flagged for human review{RESET}")

    reasoning = result.get("reasoning", "")
    if reasoning:
        print(f"  Reasoning  : {DIM}{reasoning}{RESET}")

    alts = result.get("alternatives", [])
    if alts:
        alt_str = "  |  ".join(f"{a['category']} ({a['score']}%)" for a in alts[:2])
        print(f"  Others     : {DIM}{alt_str}{RESET}")

    print(f"  Time       : {elapsed:.2f}s")


def print_summary(results_log: list):
    total = len(results_log)
    correct = sum(1 for r in results_log if r["match"])
    flagged = sum(1 for r in results_log if r["flagged"])
    avg_conf = sum(r["confidence"] for r in results_log) / total
    avg_time = sum(r["elapsed"] for r in results_log) / total

    print(f"\n{BOLD}{'═'*60}")
    print(f"  SIMULATION SUMMARY")
    print(f"{'═'*60}{RESET}")
    print(f"  Documents processed : {total}")
    print(f"  Correct matches     : {GREEN}{correct}/{total}{RESET}")
    print(f"  Flagged for review  : {YELLOW}{flagged}{RESET}")
    print(f"  Avg confidence      : {avg_conf:.1f}%")
    print(f"  Avg processing time : {avg_time:.2f}s")
    print(f"{'═'*60}\n")

    print(f"  {'ID':<10} {'Category':<25} {'Conf':>5}  {'Method':<15} {'OK?'}")
    print(f"  {'-'*70}")
    for r in results_log:
        ok = f"{GREEN}✓{RESET}" if r["match"] else (f"{YELLOW}~{RESET}" if "uncategorized" in r["expected"].lower() else f"{RED}✗{RESET}")
        print(f"  {r['id']:<10} {r['category']:<25} {r['confidence']:>4}%  {r['method']:<15} {ok}")
    print()


def main():
    print(f"\n{BOLD}{'═'*60}")
    print(f"  DOCUMENT CATEGORIZATION PIPELINE — SIMULATION")
    print(f"  {len(DUMMY_DOCUMENTS)} documents  |  {len(THESAURUS)} categories")
    print(f"{'═'*60}{RESET}\n")

    results_log = []

    for i, doc in enumerate(DUMMY_DOCUMENTS):
        print(f"{DIM}Processing {i+1}/{len(DUMMY_DOCUMENTS)}...{RESET}", end="\r")
        t0 = time.time()
        try:
            result = categorize(doc["text"])
        except Exception as e:
            print(f"{RED}Error on {doc['id']}: {e}{RESET}")
            continue
        elapsed = time.time() - t0

        print_result(doc, result, elapsed)

        expected_lower = doc["expected"].lower()
        got_lower = result.get("category", "").lower()
        is_match = got_lower == expected_lower or "uncategorized" in expected_lower

        results_log.append({
            "id": doc["id"],
            "category": result.get("category", "N/A"),
            "confidence": result.get("confidence", 0),
            "method": result.get("method", ""),
            "match": is_match,
            "expected": doc["expected"],
            "flagged": result.get("flag_for_review", False),
            "elapsed": elapsed,
        })

        if i < len(DUMMY_DOCUMENTS) - 1:
            time.sleep(0.5)

    print_summary(results_log)


if __name__ == "__main__":
    main()