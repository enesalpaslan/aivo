#!/usr/bin/env bash
# D-001…D-009 hata kayıtlarını GitHub Issues'a aktarır (yönerge §6.2).
# Gerekli: GitHub CLI ve oturum →  brew install gh && gh auth login
# Kullanım (depo kökünden): tools/reports/create_issues.sh
# Her hata için bir Issue açar; düzeltilmiş olanları kapatır. Bir kez çalıştırın.
set -euo pipefail
REPO="enesalpaslan/aivo"
gh label create bug --repo "$REPO" --color d73a4a 2>/dev/null || true
for l in "severity:high" "severity:medium" "severity:low" "P1" "P2" "P3"; do gh label create "$l" --repo "$REPO" 2>/dev/null || true; done

issue() { # id başlık severity priority closed(0/1) gövde
  url=$(gh issue create --repo "$REPO" --title "[$1] $2" --label bug --label "severity:$3" --label "$4" --body "$6")
  echo "$1 → $url"
  if [ "$5" = 1 ]; then gh issue close "$url" --repo "$REPO" --reason completed --comment "Düzeltildi ve yeniden test edildi (Retest Pass). Ayrıntı: 07_Defect_Management/Bug_Report.xlsx"; fi
}
B="Ayrıntı (ortam, yeniden üretme, beklenen/gerçek, kök neden, retest): 07_Defect_Management/Bug_Report.xlsx ve Defect_Log.md"
issue D-001 "Geçersiz eski belirteçle /kayit sayfası /giris'e yönleniyor" medium P2 1 "Gereksinim: FR-01, FR-03 · Test: MT-02 · Düzeltme: f69b8e7 · $B"
issue D-002 "Açıklama kaydı onay mesajı görünmüyor" low P3 1 "Gereksinim: FR-09 · Test: MT-06 · Düzeltme: ad216db · $B"
issue D-003 "Erişim günlüğü OAuth code/state değerlerini açık yazıyor" high P1 1 "Gereksinim: FR-04, NFR-03 · Test: MT-07 · Düzeltme: f7e9991 · $B"
issue D-004 "Aktif yayınlı projede senaryo hatasında yönlendirme eksik" low P3 1 "Gereksinim: FR-07, AC-05.4 · Test: MT-08 · Düzeltme: 3de38a8 · $B"
issue D-005 "Referans verisi geçersiz sektör yazıyor" medium P2 1 "Gereksinim: SRS 2.6, FR-15 · Test: PT-03 · Düzeltme: a283c3d (v1.1, CR-01) · $B"
issue D-006 "Seri hattında beklenmeyen hata çalıştırmayı RUNNING'de bırakıyor" medium P2 1 "Gereksinim: FR-18, NFR-05 · Test: PT-03 · Düzeltme: a283c3d (v1.1, CR-01) · $B"
issue D-007 "Windows CRLF ile alınan kopyada bash betikleri çalışmıyor" medium P2 0 "Gereksinim: README, NFR-09 · Durum: ertelendi · $B"
issue D-008 "Kullanılabilirlik testinde 2. katılımcı Instagram bağlayamıyor" medium P1 0 "Gereksinim: FR-04, NFR-07 · Durum: ertelendi, geçici çözüm belgelendi · $B"
issue D-009 "5 onay testi İstanbul 17:00–18:00 arasında başarısız" low P3 0 "Gereksinim: FR-19, BR-17 · Durum: ertelendi · $B"
