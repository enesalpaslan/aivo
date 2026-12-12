"""Final teslim tablolarını (XLSX) gerçek test çıktılarından üretir.

    uv run --no-project --with openpyxl python tools/reports/build_deliverables.py

Girdiler (hepsi depoda): SRS (gereksinimler), User_Stories (gereksinim → hikâye/AC),
`05_Dynamic_Testing/raw/` (JUnit XML ve gereksinim etiketleri: v1.0 ve v1.1 koşuları),
`06_Validation/MANUAL_TESTS.md` (sistem testi sonuçları), aşağıdaki el tabloları
(temsilî test senaryoları, riskler, hata kayıtlarının ek alanları).

Çıktılar: 02_Test_Planning/{Risk_Analysis,Test_Cases,Traceability_Matrix}.xlsx,
07_Defect_Management/Bug_Report.xlsx.
"""

# ruff: noqa: E501 — tablo satırları tek satırda okunur kalsın

import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "traceability"))
from traceability import parse_requirements  # noqa: E402

RAW = ROOT / "05_Dynamic_Testing" / "raw"
V10, V11 = "11aca35", "3295ee6"
REPO = "https://github.com/enesalpaslan/aivo"
HEAD_FILL = PatternFill("solid", fgColor="DDEBF7")
RESULT_FILL = {
    "Pass": PatternFill("solid", fgColor="E2EFDA"),
    "Fail": PatternFill("solid", fgColor="F8CBAD"),
    "Blocked": PatternFill("solid", fgColor="FFE699"),
    "Not Run": PatternFill("solid", fgColor="EDEDED"),
}


def sheet(
    wb: Workbook, title: str, header: list[str], rows: list[list], first: bool = False
) -> None:
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.append(header)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = HEAD_FILL
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for r in rows:
        ws.append(r)
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if isinstance(c.value, str) and c.value in RESULT_FILL:
                c.fill = RESULT_FILL[c.value]
    for i, h in enumerate(header, 1):
        width = max([len(str(h))] + [min(len(str(r[i - 1] or "")), 60) for r in rows[:300]] + [8])
        ws.column_dimensions[get_column_letter(i)].width = min(width + 2, 62)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions


# ---------------------------------------------------------------- girdiler


def junit(path: Path) -> dict[str, str]:
    out = {}
    for tc in ET.parse(path).iter("testcase"):  # noqa: S314 — kendi ürettiğimiz JUnit çıktısı
        name = f"{tc.get('classname')}::{tc.get('name')}"
        res = "Pass"
        if tc.find("failure") is not None or tc.find("error") is not None:
            res = "Fail"
        elif tc.find("skipped") is not None:
            res = "Not Run"
        out[name] = res
    return out


def nodeid_to_junit(nodeid: str) -> str:
    """pytest nodeid → JUnit `classname::name` (sınıf içindeki testlerde sınıf adı classname'e girer)."""
    path, _, rest = nodeid.partition("::")
    parts = rest.split("::")
    return ".".join([path.removesuffix(".py").replace("/", "."), *parts[:-1]]) + "::" + parts[-1]


def module_of(ref: str) -> str:
    m = re.search(r"tests/[\w/]+\.py", ref)
    return m.group(0).removesuffix(".py").replace("/", ".") if m else ""


def level_of(nodeid: str) -> str:
    return {
        "unit": "Unit",
        "api": "Integration",
        "integration": "Integration",
        "security": "Integration (güvenlik)",
    }[nodeid.split("/")[1]]


def story_map() -> dict[str, str]:
    text = (ROOT / "01_Requirements" / "src" / "User_Stories.md").read_text(encoding="utf-8")
    out = {}
    for line in text.splitlines():
        m = re.match(r"\| ((?:FR|NFR|BR)-\d{2}(?:, (?:FR|NFR|BR)-\d{2})*) \| (.+) \|$", line)
        if m:
            for rid in m.group(1).split(", "):
                out[rid] = m.group(2).strip()
    return out


# BR'ler hikâyelere FR'ler üzerinden bağlıdır (SRS 5.1 "ihlal sonucu" ve ilgili FR)
BR_FR = {
    "BR-01": "FR-05, FR-17",
    "BR-02": "FR-05, FR-16",
    "BR-03": "FR-08",
    "BR-04": "FR-10",
    "BR-05": "FR-10, FR-11",
    "BR-06": "FR-10, FR-11",
    "BR-07": "FR-09, FR-10",
    "BR-08": "FR-12",
    "BR-09": "FR-12",
    "BR-10": "FR-02",
    "BR-11": "FR-01",
    "BR-12": "FR-15",
    "BR-13": "FR-06, FR-09, FR-15",
    "BR-14": "FR-16",
    "BR-15": "FR-17",
    "BR-16": "FR-18",
    "BR-17": "FR-19",
    "BR-18": "FR-05, FR-16",
}

# ---------------------------------------------------------------- el tabloları

# Temsilî test senaryoları (Test Case Specification). Sonuç: v1.1 koşusu; MT'ler kendi tarihleri.
# (ID, gereksinim, amaç, seviye, teknik, tür, ön koşul, test verisi, adımlar, beklenen, otomatik test / kanıt)
TC = [
    (
        "UT-BVA-01",
        "BR-11, FR-01",
        "Parola alt sınırının bir altı reddedilir",
        "Unit",
        "Boundary Value Analysis",
        "Negatif",
        "—",
        "`Abcdef1` (7)",
        "is_valid_password çağrılır",
        "Geçersiz",
        "backend/tests/unit/test_rules_account.py::test_password_rule_br_11",
    ),
    (
        "UT-BVA-02",
        "BR-11, FR-01",
        "Parola alt sınırı kabul edilir",
        "Unit",
        "Boundary Value Analysis",
        "Pozitif",
        "—",
        "`Abcdefg1` (8)",
        "〃",
        "Geçerli",
        "〃",
    ),
    (
        "UT-BVA-03",
        "BR-11, FR-01",
        "Parola üst sınırı kabul edilir",
        "Unit",
        "Boundary Value Analysis",
        "Pozitif",
        "—",
        "64 karakter",
        "〃",
        "Geçerli",
        "〃",
    ),
    (
        "UT-BVA-04",
        "BR-11, FR-01",
        "Parola üst sınırının bir üstü reddedilir",
        "Unit",
        "Boundary Value Analysis",
        "Negatif",
        "—",
        "65 karakter",
        "〃",
        "Geçersiz",
        "〃",
    ),
    (
        "UT-BVA-05",
        "BR-05, FR-10",
        "Yayın penceresi: 14 dk reddedilir, 15 dk kabul",
        "Unit",
        "Boundary Value Analysis",
        "Pozitif/Negatif",
        "RENDERED proje, aktif hesap",
        "şimdi+14 dk, +15 dk, +30 gün, +30 gün 1 dk",
        "schedule_post",
        "14 dk ve 30 g+1 dk `SCHEDULE_OUT_OF_WINDOW`; 15 dk ve 30 g kabul",
        "backend/tests/unit/test_post_scheduling.py::test_r5_window",
    ),
    (
        "UT-BVA-06",
        "BR-06, FR-10",
        "Aynı hesapta 60 dk kuralı (iki yön)",
        "Unit",
        "Boundary Value Analysis",
        "Pozitif/Negatif",
        "20:00'de planlı yayın",
        "±59, ±60, 0 dk",
        "schedule_post",
        "±59 ve 0 `SCHEDULE_CONFLICT`; ±60 kabul",
        "backend/tests/unit/test_post_scheduling.py::test_r6_conflict_boundaries",
    ),
    (
        "UT-BVA-07",
        "BR-15, FR-17",
        "Konu tekrarı 30 gün penceresi",
        "Unit",
        "Boundary Value Analysis",
        "Pozitif/Negatif",
        "Yayınlanmış konu",
        "29 g, 30 g − 1 sn, 30 g, 30 g + 1 sn, 31 g",
        "is_duplicate",
        "≤ 30 g tekrar; > 30 g tekrar değil",
        "backend/tests/unit/test_rules_topics.py::test_published_within_30_days",
    ),
    (
        "UT-EP-01",
        "FR-01",
        "Geçerli e-posta sınıfı",
        "Unit",
        "Equivalence Partitioning",
        "Pozitif",
        "—",
        "`elif@kahveci.test`, `a.b+c@alt.alan.com`",
        "is_valid_email",
        "Geçerli",
        "backend/tests/unit/test_rules_account.py::test_email_format_fr_01a",
    ),
    (
        "UT-EP-02",
        "FR-01",
        "Geçersiz e-posta sınıfları",
        "Unit",
        "Equivalence Partitioning",
        "Negatif",
        "—",
        "`@` yok, alan adı yok, boşluk, çift `@`, boş",
        "is_valid_email",
        "Geçersiz",
        "〃",
    ),
    (
        "UT-EP-03",
        "BR-11",
        "Parola karakter sınıfları",
        "Unit",
        "Equivalence Partitioning",
        "Pozitif/Negatif",
        "—",
        "büyük harf yok / küçük yok / rakam yok / Türkçe harfler",
        "is_valid_password",
        "Eksik sınıf geçersiz; Türkçe harfler geçerli",
        "backend/tests/unit/test_rules_account.py::test_password_rule_br_11",
    ),
    (
        "UT-DT-01",
        "FR-10, SRS 5.3",
        "Karar tablosu R1–R8 (her sütun) ve koşul sırası",
        "Unit",
        "Decision Table Testing",
        "Pozitif/Negatif",
        "World fikstürü",
        "Her kural için tek koşulu bozan veri",
        "schedule_post",
        "R1 VIDEO_NOT_RENDERED … R7 CAPTION_INVALID, R8 kabul; birden çok bozuklukta ilk koşulun kodu",
        "backend/tests/unit/test_post_scheduling.py (test_r1…test_r8, test_r5_before_r6_and_r4_before_r5, test_r6_before_r7)",
    ),
    (
        "UT-DT-02",
        "FR-18, SRS 5.5",
        "Seri çalıştırması karar tablosu S1–S5",
        "Unit",
        "Decision Table Testing",
        "Pozitif/Negatif",
        "ACTIVE seri",
        "Kuyruk boş / kota dolu / hesap yok / çakışma / kabul",
        "decide_run",
        "QUEUE_EMPTY, QUOTA_EXCEEDED, ACCOUNT_NOT_AVAILABLE, SCHEDULE_CONFLICT, üretim",
        "backend/tests/unit/test_rules_series_runs.py",
    ),
    (
        "UT-ST-01",
        "FR-11, FR-12, SRS Şekil 3",
        "Yayın durum makinesi: tüm geçerli geçişler",
        "Unit",
        "State Transition Testing",
        "Pozitif",
        "—",
        "Diyagramdaki her (durum, olay) çifti",
        "next_status",
        "Diyagramdaki hedef durum",
        "backend/tests/unit/test_post_states.py::test_allowed_transitions",
    ),
    (
        "UT-ST-02",
        "FR-11, FR-12, SRS Şekil 3",
        "Geçersiz geçişler ve son durumlar",
        "Unit",
        "State Transition Testing",
        "Negatif",
        "—",
        "Diyagramda olmayan her çift; PUBLISHED/FAILED/CANCELLED/REJECTED/EXPIRED",
        "next_status",
        "Reddedilir; son durumlardan çıkış yok",
        "backend/tests/unit/test_post_states.py::test_every_other_pair_is_rejected",
    ),
    (
        "UT-ST-03",
        "FR-16, SRS Şekil 4",
        "Seri durum makinesi",
        "Unit",
        "State Transition Testing",
        "Pozitif/Negatif",
        "—",
        "PAUSED/ACTIVE/STOPPED × olaylar",
        "next_series_status",
        "Diyagrama uygun",
        "backend/tests/unit/test_rules_series_states.py",
    ),
    (
        "UT-EG-01",
        "FR-17, BR-15",
        "Türkçe İ/ı ile konu tekrarı",
        "Unit",
        "Error Guessing",
        "Negatif",
        "—",
        "`İstanbul` / `istanbul`",
        "topic_key",
        "Aynı konu sayılır",
        "backend/tests/unit/test_rules_topics.py::test_key_is_trimmed_and_case_insensitive",
    ),
    (
        "UT-EG-02",
        "BR-03",
        "Ay dönümünde kota (İstanbul/UTC)",
        "Unit",
        "Error Guessing",
        "Pozitif",
        "Render işleri",
        "Şubat'ın ilk anı (İstanbul)",
        "get_quota",
        "Şubat'a sayılır",
        "backend/tests/unit/test_quota.py::test_month_rollover_uses_istanbul_time",
    ),
    (
        "UT-EG-03",
        "FR-18, NFR-05",
        "Seri hattında beklenmeyen istisna",
        "Unit",
        "Error Guessing",
        "Negatif",
        "RUNNING çalıştırma",
        "LookupError / RuntimeError enjekte",
        "produce / after_render",
        "SKIPPED (INTERNAL_ERROR), takılı kalmaz",
        "backend/tests/unit/test_series_production.py::test_unexpected_error_in_step1_skips_run",
    ),
    (
        "IT-01",
        "FR-08, NFR-02",
        "Proje → senaryo → render kuyruğu → FFmpeg",
        "Integration",
        "Senaryo (API + DB + iş kuyruğu)",
        "Pozitif",
        "Marka profili",
        "60 sn proje",
        "POST /script, POST /render, kuyruk boşaltılır",
        "RENDERED, 1080×1920 MP4, kota 1, bildirim",
        "backend/tests/api/test_projects_render.py::test_render_end_to_end",
    ),
    (
        "IT-02",
        "FR-08, NFR-05",
        "Adaptör hatasının yayılımı",
        "Integration",
        "Hata enjeksiyonu",
        "Negatif",
        "Senaryosu hazır proje",
        "TTS geçersiz çıktı",
        "POST /render",
        "RENDER_FAILED, TTS_FAILED, kota düşmez",
        "backend/tests/api/test_projects_render.py::test_render_tts_fault_fails_project",
    ),
    (
        "IT-03",
        "FR-18, BR-16",
        "Zamanlayıcı → seri → proje → yayın",
        "Integration",
        "Senaryo",
        "Pozitif",
        "ACTIVE seri (test modu)",
        "Saat üretim zamanına",
        "tick + kuyruk",
        "COMPLETED, PENDING_APPROVAL, bildirim",
        "backend/tests/api/test_series_production_e2e.py::test_active_series_produces_video_and_pending_post",
    ),
    (
        "IT-04",
        "FR-19, BR-17",
        "Onay sonrası ikinci karar reddedilir",
        "Integration",
        "State Transition Testing",
        "Pozitif/Negatif",
        "Onay bekleyen yayın",
        "approve, sonra reject",
        "POST /approve, POST /reject",
        "200 SCHEDULED; 409 POST_STATE_INVALID",
        "backend/tests/api/test_approval_api.py::test_approve_then_second_call_state_invalid",
    ),
    (
        "IT-05",
        "NFR-05",
        "Hata işleyicileri",
        "Integration",
        "Equivalence Partitioning",
        "Negatif",
        "—",
        "Eksik alan, yanlış tip, bozuk JSON, istisna",
        "HTTP istekleri",
        "400 VALIDATION_ERROR + alanlar; 500 INTERNAL_ERROR, iç bilgi yok",
        "backend/tests/api/test_error_handlers.py",
    ),
    (
        "IT-06",
        "NFR-04, FR-03",
        "Erişim matrisi",
        "Integration",
        "Decision Table Testing",
        "Negatif",
        "Rota listesi",
        "43 uç nokta × belirteç durumları × rol; 26 uç nokta × başka hesap",
        "HTTP istekleri",
        "401 / 403 / 404",
        "backend/tests/api/test_access_matrix.py",
    ),
    (
        "IT-07",
        "NFR-06",
        "Göç ↔ model şeması",
        "Integration",
        "Senaryo",
        "Pozitif",
        "Boş DB",
        "upgrade head, downgrade base, upgrade",
        "Alembic",
        "Şema modellerle aynı",
        "backend/tests/integration/test_migrations.py",
    ),
    (
        "IT-08",
        "NFR-06",
        "SIGKILL sonrası yeniden başlatma",
        "Integration",
        "Error Guessing",
        "Pozitif",
        "Gerçek uvicorn süreci",
        "Yarım render/yayın/seri",
        "SIGKILL + başlat",
        "Veri %100 korunur; yarım işler düzgün kapanır",
        "backend/tests/integration/test_restart.py",
    ),
    (
        "IT-09",
        "NFR-03",
        "Hassas veri taraması",
        "Integration",
        "Senaryo",
        "Pozitif",
        "—",
        "Tam kullanıcı akışı",
        "DB, yanıt, günlük taraması",
        "Düz metin parola/belirteç 0",
        "backend/tests/security/test_sensitive_data.py",
    ),
    (
        "IT-10",
        "NFR-05",
        "SQL enjeksiyonu",
        "Integration",
        "Error Guessing",
        "Negatif",
        "İki işletme",
        "12 SQL yükü",
        "Metin alanları, sorgu/yol parametreleri",
        "500 yok, sızıntı yok",
        "backend/tests/security/test_input_robustness.py",
    ),
    (
        "PT-01",
        "NFR-01",
        "API yanıt süresi",
        "System (performans)",
        "Yük testi",
        "Pozitif",
        "Referans veri",
        "20 kullanıcı, 30 sn artış + 5 dk",
        "Locust",
        "p95 ≤ 2 sn, hata < %1",
        "05_Dynamic_Testing/reports/NFR-01_yuk_testi.md",
    ),
    (
        "PT-02",
        "NFR-02",
        "Render süresi",
        "System (performans)",
        "Ölçüm",
        "Pozitif",
        "Pro hesap",
        "6 sahne, 60 sn, 10 ölçüm",
        "tools/perf/run_render_benchmark.sh",
        "≥ 9/10 ≤ 120 sn",
        "05_Dynamic_Testing/reports/NFR-02_render_suresi.md",
    ),
    (
        "PT-03",
        "NFR-08",
        "Zamanlayıcı zamanlılığı",
        "System (performans)",
        "Ölçüm",
        "Pozitif",
        "Referans veri",
        "20 yayın, 10 slot",
        "tools/perf/run_scheduler_timeliness.sh",
        "%100 ≤ 2 dk",
        "05_Dynamic_Testing/reports/NFR-08_zamanlayici.md",
    ),
    (
        "UX-01",
        "NFR-07",
        "Kullanılabilirlik (G1–G3)",
        "System (kullanılabilirlik)",
        "Gözlem + süre",
        "Pozitif",
        "≥ 3 ekip dışı katılımcı",
        "Görev kartları",
        "06_Validation/Usability_Test.md",
        "≥ %80 yardımsız; G1+G2 ortanca ≤ 7 dk",
        "06_Validation/Usability_Test.md",
    ),
]
MT_TITLES = {}
MT_REQ = {
    "MT-01": "NFR-05",
    "MT-02": "FR-01, FR-02, BR-10, BR-11",
    "MT-03": "FR-15, BR-12",
    "MT-04": "FR-05, FR-06, FR-07, BR-01, BR-13",
    "MT-05": "FR-08, BR-03",
    "MT-06": "FR-09, BR-07",
    "MT-07": "FR-04, NFR-03",
    "MT-08": "FR-10, FR-11, BR-04, BR-05, BR-06",
    "MT-09": "FR-12, BR-08, BR-09",
    "MT-10": "FR-16, FR-17, BR-14, BR-15",
    "MT-11": "FR-18, BR-16",
    "MT-12": "FR-19, BR-17",
    "MT-13": "FR-13",
    "MT-14": "FR-14, FR-03",
    "MT-15": "FR-16, FR-18, FR-19, NFR-06",
    "MT-16": "README, C-03",
    "MT-17": "v1.1 CR-02",
}
MT_RUNS = [  # (MT, tarih, sonuç, commit, Bug ID, not)
    ("MT-01", "10.12.2026", "Pass", "7acbd3d", "", ""),
    ("MT-02", "10.12.2026", "Fail", "—", "D-001", "1. deneme"),
    ("MT-02", "10.12.2026", "Pass", "0ec6204", "", "Retest (D-001 düzeltmesi f69b8e7)"),
    ("MT-03", "10.12.2026", "Pass", "a5dfd88", "", ""),
    ("MT-04", "11.12.2026", "Pass", "3abc478", "", ""),
    ("MT-05", "11.12.2026", "Pass", "b1fedf3", "", ""),
    ("MT-06", "11.12.2026", "Fail", "—", "D-002", "1. deneme"),
    ("MT-06", "11.12.2026", "Pass", "b798390", "", "Retest (D-002 düzeltmesi ad216db)"),
    ("MT-07", "11.12.2026", "Fail", "—", "D-003", "1. deneme"),
    ("MT-07", "11.12.2026", "Pass", "af67c6c", "", "Retest (D-003 düzeltmesi f7e9991)"),
    (
        "MT-08",
        "11.12.2026",
        "Pass",
        "3de38a8",
        "D-004",
        "D-004 bulundu ve aynı commit'te düzeltildi",
    ),
    ("MT-09", "11.12.2026", "Pass", "17c0aff", "", "D-004 retest"),
    ("MT-10", "11.12.2026", "Pass", "27a5d8d", "", ""),
    ("MT-11", "11.12.2026", "Pass", "f5ff90d", "", ""),
    ("MT-12", "11.12.2026", "Pass", "1e4ecf3", "", ""),
    ("MT-13", "11.12.2026", "Pass", "3ff91d2", "", ""),
    ("MT-14", "11.12.2026", "Pass", "a56e770", "", ""),
    ("MT-15", "11.12.2026", "Pass", "bb5f35d", "", ""),
    ("MT-16", "—", "Not Run", "—", "", "v1.1 etiketi sonrası temiz kurulum"),
    ("MT-17", "—", "Not Run", "—", "", "v1.1 sonrası (gerçek LLM anahtarı, [KULLANICI])"),
]
PERF_RUNS = [
    ("PT-01", "11.12.2026", "Pass", "1c68e27", "", "p95 14/13 ms, 0 hata"),
    ("PT-02", "11.12.2026", "Pass", "11aca35", "", "10/10, medyan 6,1 sn"),
    (
        "PT-03",
        "11.12.2026",
        "Pass",
        "a283c3d",
        "D-005, D-006",
        "1. koşu Pass ama günlükte 2 hata; düzeltme sonrası 2. koşu Pass, günlük temiz",
    ),
    (
        "UX-01",
        "—",
        "Not Run",
        "—",
        "D-008",
        "Gerçek katılımcı bekleniyor; D-008 2. katılımcıyı engeller",
    ),
]
UAT = [
    (f"UAT-0{i}", t)
    for i, t in enumerate(
        [
            "İşletme kaydı, marka profili ve sosyal hesap bağlama",
            "Tek seferlik kampanya videosu",
            "Kendi senaryosuyla video ve yasaklı kelime denetimi",
            "Elle yayın planlama ve kural ihlalleri",
            "İçerik serisi kurma",
            "Seri videosunun üretilmesi, onaylanması ve yayınlanması",
            "Seri videosunun reddedilmesi",
        ],
        1,
    )
]

RISKS = [
    (
        "R1",
        "Mock dış servisler gerçek davranışı göstermeyebilir",
        "FR-06, FR-08, FR-12, C-01",
        3,
        3,
        "Adaptör arayüzü + hata/gecikme enjeksiyonu; sandbox uçtan uca; gerçek LLM v1.1",
        "Hata enjeksiyonu, MT-07, MT-09",
        "Malik E. Alpaslan",
        "Kısmen (kalan risk)",
    ),
    (
        "R2",
        "Zamana bağlı mantığın yanlış çalışması",
        "FR-12, FR-18, FR-19, BR-08, BR-16, BR-17, NFR-08",
        4,
        4,
        "Enjekte saat, test modu saati, gerçek saatle NFR-08 ölçümü",
        "MT-09, MT-11, MT-12, MT-15, PT-03",
        "Malik E. Alpaslan",
        "Evet → D-009",
    ),
    (
        "R3",
        "Test verisinin gerçekçi olmaması",
        "NFR-01, NFR-02, NFR-08",
        3,
        3,
        "SRS 2.6 hacminde deterministik referans veri, testle doğrulanır",
        "test_reference_data.py",
        "Malik E. Alpaslan",
        "Evet → D-005",
    ),
    (
        "R4",
        "Arka plan işlerinde sessiz hata",
        "FR-18, NFR-05, NFR-06",
        3,
        5,
        "Günlük, SKIPPED + bildirim, SIGKILL testi",
        "IT-08, test_series_production.py",
        "Malik E. Alpaslan",
        "Evet → D-006",
    ),
    (
        "R5",
        "Erişim kontrolünün unutulması",
        "NFR-04, FR-03",
        3,
        5,
        "Rota listesinden üretilen erişim matrisi",
        "IT-06 / ST-01",
        "Malik E. Alpaslan",
        "Hayır",
    ),
    (
        "R6",
        "Gizli bilgi sızıntısı",
        "NFR-03, C-02",
        3,
        5,
        ".env git dışı, gizli bilgi taraması, günlük maskeleme",
        "IT-09, MT-07",
        "Malik E. Alpaslan",
        "Evet → D-003",
    ),
    (
        "R7",
        "Aynı işe aynı anda girilmesi",
        "—",
        2,
        2,
        "Görev sahiplenme commit'i, devir notu",
        "—",
        "Ekip",
        "Hayır",
    ),
    (
        "R8",
        "Tarayıcı otomasyonunun kullanılamaması",
        "Sistem testleri",
        3,
        2,
        "Yerleşik tarayıcı yedeği",
        "—",
        "Malik E. Alpaslan",
        "Evet (yedek kullanıldı)",
    ),
    (
        "R9",
        "Kullanılabilirlik/UAT için ekip dışı kişiye erişim",
        "NFR-07, SC-07",
        4,
        3,
        "Erken hazırlık, kılavuz ve kartlar",
        "UX-01, UAT-01…07",
        "Ekip arkadaşı (tigergetir)",
        "Açık",
    ),
    (
        "R10",
        "Farklı işletim sisteminde kurulumun bozulması",
        "README, C-03",
        3,
        3,
        "Temiz kurulum testi, farklı ortamda deneme",
        "MT-16, kurulum denemesi",
        "Ekip arkadaşı (tigergetir)",
        "Evet → D-007",
    ),
    (
        "R11",
        "Kullanılabilirlik protokolünün ortamla çakışması",
        "NFR-07, FR-04",
        3,
        3,
        "Moderatör deneme turu",
        "Deneme turu",
        "Ekip arkadaşı (tigergetir)",
        "Evet → D-008",
    ),
]

# Hata kayıtları (Defect_Log.md + yönerge §6.2 alanları)
BUGS = [  # id, başlık, gereksinim, test, bulunan sürüm, ortam, adımlar, beklenen, gerçek, severity, priority, sorumlu, durum, kök neden, düzeltme commit, düzeltilen sürüm, retest
    (
        "D-001",
        "Geçersiz eski belirteçle /kayit sayfası /giris'e yönleniyor",
        "FR-01, FR-03",
        "MT-02",
        "geliştirme (10.12.2026)",
        "macOS, Chrome",
        "Giriş yap → oturumu sunucuda geçersiz kıl → /kayit aç",
        "Kayıt ekranı açılır",
        "/giris'e yönlenir",
        "Medium",
        "P2",
        "Malik E. Alpaslan",
        "Closed",
        "Genel 401 işleyicisi herkese açık sayfalarda da yönlendiriyordu",
        "f69b8e7",
        "v1.0",
        "Pass (MT-02 retest; auth.test.tsx D-001)",
    ),
    (
        "D-002",
        "Açıklama kaydı onay mesajı görünmüyor",
        "FR-09",
        "MT-06",
        "geliştirme (11.12.2026)",
        "macOS, yerleşik tarayıcı",
        "Açıklama yaz → Açıklamayı kaydet",
        '"Açıklama kaydedildi." mesajı',
        "Mesaj yok (kayıt doğru)",
        "Low",
        "P3",
        "Malik E. Alpaslan",
        "Closed",
        "Önbellek güncellemesi formu yeniden oluşturup mesaj durumunu siliyordu",
        "ad216db",
        "v1.0",
        "Pass (MT-06 retest; captions.test.tsx D-002)",
    ),
    (
        "D-003",
        "Erişim günlüğü OAuth code/state değerlerini açık yazıyor",
        "FR-04, NFR-03",
        "MT-07",
        "geliştirme (11.12.2026)",
        "macOS",
        "Sosyal hesap bağla → logs/app.log",
        "Kod ve state maskeli",
        "Açık yazılıyor",
        "High",
        "P1",
        "Malik E. Alpaslan",
        "Closed",
        "Maskeleme yalnızca anahtar adlarına bakıyordu, sorgu dizesine bakmıyordu",
        "f7e9991",
        "v1.0",
        "Pass (MT-07 retest; test_logging.py d003)",
    ),
    (
        "D-004",
        "Aktif yayınlı projede senaryo hatasında yönlendirme eksik",
        "FR-07, AC-05.4",
        "MT-08",
        "geliştirme (11.12.2026)",
        "macOS, yerleşik tarayıcı",
        "RENDERED projeye yayın planla → senaryoyu değiştir → kaydet",
        "Önce yayını iptal etmesi gerektiği söylenir",
        'Yalnızca "planlı yayınları var"',
        "Low",
        "P3",
        "Malik E. Alpaslan",
        "Closed",
        "Hata metninde AC-05.4 yönlendirmesi yoktu",
        "3de38a8",
        "v1.0",
        "Pass (MT-09; projects.test.tsx D-004)",
    ),
    (
        "D-005",
        "Referans verisi geçersiz sektör yazıyor; seri üretimi çöküyor",
        "SRS 2.6, FR-15",
        "PT-03",
        "v1.0 (11aca35)",
        "macOS, referans ortam",
        "seed_reference.py → ACTIVE serinin üretim zamanı",
        "Üretim başlar",
        "LookupError: 'BEAUTY' …",
        "Medium",
        "P2",
        "Malik E. Alpaslan",
        "Closed",
        "Sektörler sabit metin listesinden yazılmıştı; enum dışı değerler",
        "a283c3d",
        "v1.1",
        "Pass (PT-03 2. koşu; test_reference_data.py)",
    ),
    (
        "D-006",
        "Seri hattında beklenmeyen hata çalıştırmayı RUNNING'de bırakıyor",
        "FR-18, NFR-05",
        "PT-03",
        "v1.0 (11aca35)",
        "macOS, referans ortam",
        "D-005 profiliyle ACTIVE serinin üretimi",
        "SKIPPED + bildirim",
        "RUNNING'de kalır",
        "Medium",
        "P2",
        "Malik E. Alpaslan",
        "Closed",
        "Yalnızca AppError yakalanıyordu",
        "a283c3d",
        "v1.1",
        "Pass (test_series_production.py unexpected_error)",
    ),
    (
        "D-007",
        "Windows CRLF ile alınan kopyada bash betikleri çalışmıyor",
        "README, NFR-09",
        "Kurulum denemesi",
        "v1.1 adayı (b8c7c92)",
        "Windows 11 + WSL, Git autocrlf",
        "Windows'ta clone → bash tools/dev.sh",
        "Uygulama başlar",
        "$'\\r': command not found",
        "Medium",
        "P2",
        "Malik E. Alpaslan",
        "Deferred (Open)",
        "Depoda .gitattributes yok; Windows git satır sonlarını dönüştürüyor",
        "—",
        "—",
        "Not Run",
    ),
    (
        "D-008",
        "Kullanılabilirlik testinde 2. katılımcı Instagram bağlayamıyor",
        "FR-04, NFR-07",
        "UX-01 deneme turu",
        "v1.1 adayı (b8c7c92)",
        "Windows/WSL ve bulut",
        "Kullanıcı A bağlar (aivo_demo) → Kullanıcı B aynı adım",
        "İki kullanıcı da bağlanır (test protokolü)",
        "409 ACCOUNT_ALREADY_CONNECTED",
        "Medium",
        "P1",
        "Malik E. Alpaslan",
        "Deferred (Open)",
        "Sandbox varsayılan hesap adı herkes için aynı; uygulama FR-04c'ye uygun, test protokolü eksik",
        "—",
        "—",
        "Not Run (geçici çözüm: hesap adına katılımcı kodu)",
    ),
    (
        "D-009",
        "5 onay testi 17:00–18:00 arasında başarısız",
        "FR-19, BR-17",
        "IT-04 (test_approval_api.py)",
        "v1.1 adayı (b8c7c92)",
        "Herhangi; İstanbul 17:00–18:00",
        "17:30'da pytest tests/api/test_approval_api.py",
        "5 Pass",
        "5 Fail",
        "Low",
        "P3",
        "Malik E. Alpaslan",
        "Deferred (Open)",
        "Test modu saati gerçek saatle başlıyor; sabit 18:00 slotunun onay penceresi kapanmış oluyor",
        "—",
        "—",
        "Not Run (17:30'da yeniden üretildi: 5 Fail; 09:00/16:30: 5 Pass)",
    ),
]


# ---------------------------------------------------------------- üretim


def main() -> int:
    reqs = parse_requirements(
        (ROOT / "01_Requirements" / "src" / "SRS.md").read_text(encoding="utf-8")
    )
    stories = story_map()
    tags = json.loads((RAW / f"backend_reqs_{V11}.json").read_text(encoding="utf-8"))
    r11 = junit(RAW / f"backend_junit_{V11}.xml")
    r10 = junit(RAW / f"backend_junit_{V10}.xml")
    fe = junit(RAW / f"frontend_junit_{V11}.xml")

    # --- Risk_Analysis.xlsx
    wb = Workbook()
    sheet(
        wb,
        "Risk analizi",
        [
            "Risk ID",
            "Risk",
            "İlgili gereksinim",
            "Olasılık (1–5)",
            "Etki (1–5)",
            "Skor (O×E)",
            "Seviye",
            "Önlem",
            "Öncelikli testler",
            "Sorumlu",
            "Gerçekleşti mi?",
        ],
        [
            [
                r[0],
                r[1],
                r[2],
                r[3],
                r[4],
                r[3] * r[4],
                "Yüksek" if r[3] * r[4] >= 12 else ("Orta" if r[3] * r[4] >= 6 else "Düşük"),
                *r[5:],
            ]
            for r in sorted(RISKS, key=lambda r: -r[3] * r[4])
        ],
        first=True,
    )
    wb.save(ROOT / "02_Test_Planning" / "Risk_Analysis.xlsx")

    # --- Test_Cases.xlsx
    wb = Workbook()
    spec, prev = [], ""
    for t in TC:
        prev = prev if t[10] == "〃" else t[10]
        spec.append([t[0], t[1], t[2], t[3], t[4], t[5], t[6], t[7], t[8], t[9], prev])
    mt_text = (ROOT / "06_Validation" / "MANUAL_TESTS.md").read_text(encoding="utf-8")
    for m in re.finditer(r"^## (MT-\d+) — ([^\n]+)\n(.*?)(?=^## |\Z)", mt_text, re.S | re.M):
        steps = [ln.strip() for ln in m.group(3).splitlines() if re.match(r"\s*\d+\.", ln)]
        MT_TITLES[m.group(1)] = m.group(2)
        spec.append(
            [
                m.group(1),
                MT_REQ.get(m.group(1), ""),
                m.group(2),
                "System",
                "Senaryo (uçtan uca, gerçek tarayıcı)",
                "Pozitif/Negatif",
                "Test modu, demo veri (06_Validation/MANUAL_TESTS.md)",
                "Kurgusal hesaplar",
                "\n".join(steps),
                "Her adımın beklenen sonucu adımda yazılı",
                f"06_Validation/MANUAL_TESTS.md §{m.group(1)}",
            ]
        )
    for uid, title in UAT:
        spec.append(
            [
                uid,
                "bkz. UAT_Guide.md",
                title,
                "Acceptance",
                "Senaryo (kabul kriterleri, G-W-T)",
                "Pozitif/Negatif",
                "Test modu, temiz kurulum",
                "Moda Kahve",
                "06_Validation/UAT_Guide.md §4",
                "Kabul kriterleri",
                "06_Validation/UAT_Guide.md",
            ]
        )
    sheet(
        wb,
        "Test Case Specification",
        [
            "Test ID",
            "Gereksinim ID",
            "Amaç",
            "Seviye",
            "Teknik",
            "Tür",
            "Ön koşul",
            "Test verisi",
            "Adımlar",
            "Beklenen sonuç",
            "Otomatik test / kanıt",
        ],
        spec,
        first=True,
    )

    ex = []
    ref = ""
    for t in TC:
        ref = ref if t[10] == "〃" else t[10]
        if t[0].startswith(("UT", "IT")):
            mod = module_of(ref)
            func = ref.split("::")[1] if "::" in ref else ""
            ids = [k for k in r11 if k.startswith(mod + ":") or k.startswith(mod + ".")]
            ids = [k for k in ids if not func or k.split("::")[1].split("[")[0] == func] or ids
            res11 = "Fail" if any(r11[k] == "Fail" for k in ids) else ("Pass" if ids else "Not Run")
            ids10 = [k for k in r10 if k.startswith(mod + ":") or k.startswith(mod + ".")]
            ids10 = [
                k for k in ids10 if not func or k.split("::")[1].split("[")[0] == func
            ] or ids10
            res10 = (
                "Fail" if any(r10[k] == "Fail" for k in ids10) else ("Pass" if ids10 else "Not Run")
            )
            ex.append(
                [
                    t[0],
                    "v1.0",
                    V10,
                    "11.12.2026",
                    res10,
                    f"{sum(1 for k in ids10 if r10[k] == 'Pass')}/{len(ids10)} otomatik test geçti",
                    "",
                    f"05_Dynamic_Testing/raw/backend_junit_{V10}.xml",
                ]
            )
            ex.append(
                [
                    t[0],
                    "v1.1",
                    V11,
                    "12.12.2026",
                    res11,
                    f"{sum(1 for k in ids if r11[k] == 'Pass')}/{len(ids)} otomatik test geçti",
                    "D-009" if t[0] == "IT-04" else "",
                    f"05_Dynamic_Testing/raw/backend_junit_{V11}.xml",
                ]
            )
    for run in MT_RUNS + PERF_RUNS:
        ex.append(
            [
                run[0],
                "v1.0" if run[3] not in {"a283c3d", "1c68e27"} else "v1.1 adayı",
                run[3],
                run[1],
                run[2],
                run[5] or "Adımların hepsi beklenen gibi",
                run[4],
                "06_Validation/MANUAL_TESTS.md, 06_Validation/evidence/, 05_Dynamic_Testing/reports/",
            ]
        )
    for uid, _ in UAT:
        ex.append(
            [
                uid,
                "v1.1",
                "—",
                "—",
                "Not Run",
                "Bağımsız grup tarafından yürütülecek",
                "",
                "06_Validation/UAT_Report.md",
            ]
        )
    sheet(
        wb,
        "Yürütme kaydı",
        ["Test ID", "Sürüm", "Commit", "Tarih", "Sonuç", "Gerçek sonuç", "Bug ID", "Kanıt"],
        ex,
    )

    auto = []
    for nodeid, info in sorted(tags.items()):
        key = nodeid_to_junit(nodeid)
        auto.append(
            [
                nodeid,
                level_of(nodeid),
                ", ".join(info["reqs"]),
                r10.get(key, "Not Run (v1.0'da yok)"),
                r11.get(key, "Not Run"),
            ]
        )
    for key, res in sorted(fe.items()):
        auto.append(
            [
                "frontend: " + key,
                "Unit (arayüz)",
                ", ".join(sorted(set(re.findall(r"\b(?:FR|NFR|BR)-\d{2}\b", key)))),
                "—",
                res,
            ]
        )
    sheet(
        wb,
        "Otomatik testler",
        [
            "Test (pytest nodeid / Vitest)",
            "Seviye",
            "Gereksinim etiketi",
            f"Sonuç v1.0 ({V10})",
            f"Sonuç v1.1 ({V11})",
        ],
        auto,
    )

    counts = defaultdict(lambda: defaultdict(int))
    for row in auto:
        counts[row[1]][row[4]] += 1
    summary = [
        [
            lvl,
            c.get("Pass", 0),
            c.get("Fail", 0),
            0,
            sum(v for k, v in c.items() if k.startswith("Not Run")),
        ]
        for lvl, c in sorted(counts.items())
    ]
    sys_c = defaultdict(int)
    last = {}
    for run in MT_RUNS + PERF_RUNS:
        last[run[0]] = run[2]
    for v in last.values():
        sys_c[v] += 1
    summary.append(
        [
            "System (MT + performans + kullanılabilirlik, son sonuç)",
            sys_c["Pass"],
            sys_c["Fail"],
            sys_c["Blocked"],
            sys_c["Not Run"],
        ]
    )
    summary.append(["Acceptance (UAT)", 0, 0, 0, len(UAT)])
    sheet(wb, "Özet", ["Seviye", "Pass", "Fail", "Blocked", "Not Run"], summary)
    wb.save(ROOT / "02_Test_Planning" / "Test_Cases.xlsx")

    # --- Traceability_Matrix.xlsx
    by_req = defaultdict(list)
    for nodeid, info in tags.items():
        for rid in info["reqs"]:
            by_req[rid].append(nodeid)
    tc_by_req = defaultdict(list)
    for t in TC:
        for rid in re.findall(r"(?:FR|NFR|BR)-\d{2}", t[1]):
            tc_by_req[rid].append(t[0])
    for mt, rr in MT_REQ.items():
        for rid in re.findall(r"(?:FR|NFR|BR)-\d{2}", rr):
            tc_by_req[rid].append(mt)
    bug_by_req = defaultdict(list)
    for b in BUGS:
        for rid in re.findall(r"(?:FR|NFR|BR)-\d{2}", b[2]):
            bug_by_req[rid].append(b[0])
    rtm = []
    for rid, r in reqs.items():
        nodes = by_req.get(rid, [])
        res11 = [r11.get(nodeid_to_junit(n), "Not Run") for n in nodes]
        res10 = [r10.get(nodeid_to_junit(n)) for n in nodes if r10.get(nodeid_to_junit(n))]
        levels = sorted(
            {level_of(n) for n in nodes}
            | (
                {"System"}
                if any(x.startswith(("MT", "PT", "UX")) for x in tc_by_req[rid])
                else set()
            )
        )
        if rid == "NFR-07":
            result, res10s = "Not Run", "Not Run"
        else:
            result = (
                "Fail" if "Fail" in res11 else ("Pass" if res11 or tc_by_req[rid] else "Not Run")
            )
            res10s = "Fail" if "Fail" in res10 else ("Pass" if res10 else "—")
        bugs = bug_by_req.get(rid, [])
        retest = "; ".join(f"{b[0]}: {b[16]}" for b in BUGS if b[0] in bugs)
        story = stories.get(rid) or (f"FR üzerinden: {BR_FR[rid]}" if rid in BR_FR else "N/A")
        rtm.append(
            [
                rid,
                r.name,
                r.priority,
                r.method,
                story,
                ", ".join(dict.fromkeys(tc_by_req[rid])) or "—",
                f"{len(nodes)} otomatik test",
                ", ".join(levels) or "—",
                res10s,
                result,
                ", ".join(bugs) or "—",
                retest or "—",
                "v1.0 / v1.1",
                "02_Test_Planning/Traceability.md; 05_Dynamic_Testing/raw/",
            ]
        )
    sheet(
        wb := Workbook(),
        "RTM (gereksinim → test)",
        [
            "Req. ID",
            "Ad",
            "Öncelik",
            "Doğrulama",
            "Story / AC",
            "Test ID (temsilî)",
            "Otomatik test",
            "Test seviyesi",
            "Sonuç v1.0",
            "Sonuç v1.1",
            "Bug ID",
            "Retest",
            "Sürüm",
            "Kanıt",
        ],
        rtm,
        first=True,
    )
    rev = []
    for t in TC:
        rev.append([t[0], t[3], t[1], t[10]])
    for mt, rr in MT_REQ.items():
        rev.append([mt, "System", rr, f"06_Validation/MANUAL_TESTS.md §{mt}"])
    for nodeid, info in sorted(tags.items()):
        rev.append([nodeid, level_of(nodeid), ", ".join(info["reqs"]), "otomatik"])
    sheet(wb, "Test → gereksinim", ["Test", "Seviye", "Gereksinim(ler)", "Kaynak"], rev)
    covered = sum(1 for row in rtm if row[9] != "Not Run")
    sheet(
        wb,
        "Özet",
        ["Ölçüt", "Değer"],
        [
            ["Toplam gereksinim (FR + NFR + BR)", len(rtm)],
            ["En az bir tamamlanmış testle değerlendirilen", covered],
            ["Requirements Coverage (%)", round(covered / len(rtm) * 100, 1)],
            [
                "FR + NFR kapsamı (%)",
                round(
                    sum(
                        1 for row in rtm if row[0].startswith(("FR", "NFR")) and row[9] != "Not Run"
                    )
                    / sum(1 for row in rtm if row[0].startswith(("FR", "NFR")))
                    * 100,
                    1,
                ),
            ],
            [
                "Testi Fail olan gereksinim",
                ", ".join(row[0] for row in rtm if row[9] == "Fail") or "—",
            ],
            ["Not Run", ", ".join(row[0] for row in rtm if row[9] == "Not Run") or "—"],
        ],
    )
    wb.save(ROOT / "02_Test_Planning" / "Traceability_Matrix.xlsx")

    # --- Bug_Report.xlsx
    wb = Workbook()
    sheet(
        wb,
        "Bug Report",
        [
            "Bug ID",
            "Başlık",
            "Gereksinim",
            "Test",
            "Tespit edilen sürüm",
            "Ortam",
            "Yeniden üretme",
            "Beklenen",
            "Gerçek",
            "Severity",
            "Priority",
            "Sorumlu",
            "Durum",
            "Kök neden",
            "Düzeltme commit'i",
            "Düzeltilen sürüm",
            "Retest sonucu",
            "GitHub Issue",
            "Kanıt",
        ],
        [
            [
                *b,
                f"{REPO}/issues (bkz. tools/reports/create_issues.sh)",
                "07_Defect_Management/Defect_Log.md",
            ]
            for b in BUGS
        ],
        first=True,
    )
    sheet(
        wb,
        "Özet",
        ["Ölçüt", "Değer"],
        [
            ["Raporlanan doğrulanmış hata", len(BUGS)],
            ["Kapatılmış (Closed)", sum(1 for b in BUGS if b[12] == "Closed")],
            ["Ertelenmiş / açık", sum(1 for b in BUGS if b[12] != "Closed")],
            [
                "Defect Closure Rate (%)",
                round(sum(1 for b in BUGS if b[12] == "Closed") / len(BUGS) * 100, 1),
            ],
            [
                "Severity dağılımı",
                ", ".join(
                    f"{s}: {sum(1 for b in BUGS if b[9] == s)}"
                    for s in ["Critical", "High", "Medium", "Low"]
                ),
            ],
            [
                "Akış",
                "New → Assigned → In Progress → Resolved → Retest → Closed (tekrar başarısızsa Reopened)",
            ],
        ],
    )
    wb.save(ROOT / "07_Defect_Management" / "Bug_Report.xlsx")
    print("XLSX dosyaları yazıldı; gereksinim kapsamı:", covered, "/", len(rtm))
    return 0


if __name__ == "__main__":
    sys.exit(main())
