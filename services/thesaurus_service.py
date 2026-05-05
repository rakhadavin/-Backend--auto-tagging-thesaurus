import json
import os
from pathlib import Path
from models.schemas import ThesaurusEntry
from utils.logger import get_logger

logger = get_logger(__name__)

THESAURUS_PATH = Path(__file__).parent.parent / "data" / "thesaurus.json"

DEFAULT_THESAURUS: list[dict] = [
    {
        "canonical": "Land Freight",
        "synonyms": [
            "road transport", "trucking", "darat", "angkut truk",
            "pengiriman darat", "ground shipping", "overland cargo",
            "jasa angkut", "truk container", "land transport"
        ],
        "description": "Transport of goods via road/truck"
    },
    {
        "canonical": "Sea Freight",
        "synonyms": [
            "shipping", "ocean freight", "maritime", "kapal laut",
            "kargo laut", "vessel transport", "sea cargo", "pelayaran"
        ],
        "description": "Transport of goods via sea"
    },
    {
        "canonical": "Air Freight",
        "synonyms": [
            "air cargo", "airline freight", "udara", "angkut udara",
            "express delivery", "kargo udara", "penerbangan kargo"
        ],
        "description": "Transport of goods via air"
    },
    {
        "canonical": "Warehousing",
        "synonyms": [
            "storage", "gudang", "penyimpanan", "inventory management",
            "fulfillment center", "pergudangan", "stocking"
        ],
        "description": "Storage and inventory management"
    },
    {
        "canonical": "Human Resources",
        "synonyms": [
            "HR", "SDM", "sumber daya manusia", "personnel",
            "staffing", "recruitment", "payroll", "rekrutmen",
            "penggajian", "karyawan"
        ],
        "description": "HR, recruitment, and personnel management"
    },
    {
        "canonical": "IT & Technology",
        "synonyms": [
            "information technology", "teknologi informasi", "software",
            "hardware", "perangkat lunak", "sistem", "IT", "komputer",
            "server", "database", "aplikasi", "lisensi"
        ],
        "description": "IT infrastructure and software"
    },
    {
        "canonical": "Medical Supplies",
        "synonyms": [
            "alat kesehatan", "medis", "pharmaceutical", "healthcare equipment",
            "obat-obatan", "farmasi", "surgical", "clinic", "apotek"
        ],
        "description": "Medical and pharmaceutical supplies"
    },
    {
        "canonical": "Office Supplies",
        "synonyms": [
            "alat tulis", "ATK", "stationery", "office materials",
            "perlengkapan kantor", "kertas", "tinta printer"
        ],
        "description": "General office supplies and stationery"
    },
    {
        "canonical": "Construction & Maintenance",
        "synonyms": [
            "konstruksi", "bangunan", "renovasi", "perbaikan", "maintenance",
            "repair", "building material", "material bangunan", "civil work"
        ],
        "description": "Construction and maintenance services"
    },
    {
        "canonical": "Food & Beverage",
        "synonyms": [
            "makanan", "minuman", "catering", "food", "beverage",
            "konsumsi", "bahan makanan", "sembako", "grocery"
        ],
        "description": "Food, beverage, and catering"
    },
]


class ThesaurusService:
    def __init__(self):
        self._entries: list[ThesaurusEntry] = []
        self._load()

    def _load(self):
        if THESAURUS_PATH.exists():
            try:
                with open(THESAURUS_PATH) as f:
                    data = json.load(f)
                self._entries = [ThesaurusEntry(**e) for e in data]
                logger.info(f"Loaded {len(self._entries)} thesaurus entries from file")
                return
            except Exception as e:
                logger.warning(f"Failed to load thesaurus file: {e}, using defaults")

        self._entries = [ThesaurusEntry(**e) for e in DEFAULT_THESAURUS]
        logger.info(f"Loaded {len(self._entries)} default thesaurus entries")

    def save(self):
        THESAURUS_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(THESAURUS_PATH, "w") as f:
            json.dump([e.model_dump() for e in self._entries], f, indent=2)

    def get_all(self) -> list[ThesaurusEntry]:
        return self._entries

    def find_matches(self, text: str) -> list[tuple[ThesaurusEntry, int]]:
        """Return list of (entry, hit_count) sorted by hits desc."""
        lower_text = text.lower()
        matches = []
        for entry in self._entries:
            hits = sum(1 for syn in entry.synonyms if syn.lower() in lower_text)
            if hits > 0:
                matches.append((entry, hits))
        return sorted(matches, key=lambda x: x[1], reverse=True)

    def update(self, entries: list[ThesaurusEntry]):
        self._entries = entries
        self.save()

    def add_entry(self, entry: ThesaurusEntry):
        existing = next((e for e in self._entries if e.canonical == entry.canonical), None)
        if existing:
            existing.synonyms = list(set(existing.synonyms + entry.synonyms))
        else:
            self._entries.append(entry)
        self.save()


thesaurus_service = ThesaurusService()
