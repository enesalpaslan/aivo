import type { RouteObject } from 'react-router'
import { RedirectIfLoggedIn, RequireRole } from './auth/RequireRole'
import { Layout } from './components/Layout'
import { LegacyRedirect } from './components/LegacyRedirect'
import { LEGACY_REDIRECTS } from './components/legacyRoutes'
import { ADMIN_MENU, BUSINESS_MENU } from './components/menus'
import { AdminHomePage } from './pages/admin/AdminHomePage'
import { ApprovalDetailPage } from './pages/approvals/ApprovalDetailPage'
import { ApprovalsPage } from './pages/approvals/ApprovalsPage'
import { BrandProfilePage } from './pages/brand-profile/BrandProfilePage'
import { HomePage } from './pages/home/HomePage'
import { IdeasPage } from './pages/ideas/IdeasPage'
import { LoginPage } from './pages/login/LoginPage'
import { NotFoundPage } from './pages/not-found/NotFoundPage'
import { NotificationsPage } from './pages/notifications/NotificationsPage'
import { PostDetailPage } from './pages/posts/PostDetailPage'
import { PostsPage } from './pages/posts/PostsPage'
import { NewProjectPage } from './pages/projects/NewProjectPage'
import { ProjectDetailPage } from './pages/projects/ProjectDetailPage'
import { ProjectListPage } from './pages/projects/ProjectListPage'
import { SeriesDetailPage } from './pages/series/SeriesDetailPage'
import { SeriesFormPage } from './pages/series/SeriesFormPage'
import { SeriesListPage } from './pages/series/SeriesListPage'
import { RegisterPage } from './pages/register/RegisterPage'
import { ConnectCallbackPage } from './pages/social-accounts/ConnectCallbackPage'
import { SocialAccountsPage } from './pages/social-accounts/SocialAccountsPage'

/** Girişsiz açılabilen sayfalar; buradayken 401 yönlendirme yapmaz (D-001). */
export const PUBLIC_PATHS = ['/giris', '/kayit']

// Ekranlar SRS 6.1 listesine göre ilgili fazlarda eklenir.
// BUSINESS → "/" altı, ADMIN → "/yonetim" altı (FR-03, rol bazlı yönlendirme).
export const routes: RouteObject[] = [
  {
    element: <RedirectIfLoggedIn />,
    children: [
      { path: '/giris', element: <LoginPage /> },
      { path: '/kayit', element: <RegisterPage /> },
    ],
  },
  {
    path: '/yonetim',
    element: <RequireRole role="ADMIN" />,
    children: [
      {
        element: <Layout menu={ADMIN_MENU} />,
        children: [
          { index: true, element: <AdminHomePage /> },
          { path: '*', element: <NotFoundPage /> },
        ],
      },
    ],
  },
  {
    path: '/',
    element: <RequireRole role="BUSINESS" />,
    children: [
      {
        element: <Layout menu={BUSINESS_MENU} />,
        children: [
          { index: true, element: <HomePage /> },
          { path: 'markam', element: <BrandProfilePage /> },
          { path: 'videolar', element: <ProjectListPage /> },
          { path: 'videolar/yeni', element: <NewProjectPage /> },
          { path: 'videolar/:id', element: <ProjectDetailPage /> },
          { path: 'fikirler', element: <IdeasPage /> },
          { path: 'paylasimlar', element: <PostsPage /> },
          { path: 'paylasimlar/kontrol', element: <ApprovalsPage /> },
          { path: 'paylasimlar/kontrol/:id', element: <ApprovalDetailPage /> },
          { path: 'paylasimlar/:id', element: <PostDetailPage /> },
          { path: 'bildirimler', element: <NotificationsPage /> },
          { path: 'otomatik-planlar', element: <SeriesListPage /> },
          { path: 'otomatik-planlar/yeni', element: <SeriesFormPage /> },
          { path: 'otomatik-planlar/:id', element: <SeriesDetailPage /> },
          { path: 'otomatik-planlar/:id/duzenle', element: <SeriesFormPage /> },
          { path: 'hesaplar', element: <SocialAccountsPage /> },
          // Platform kayıtlarındaki OAuth dönüş adresi değişmez (K-87).
          { path: 'sosyal-hesaplar/geri-donus', element: <ConnectCallbackPage /> },
          // v1 adresleri → v2 adresleri (yer imleri, eski bildirim bağlantıları; K-87)
          ...LEGACY_REDIRECTS.map(([from, to]) => ({
            path: from,
            element: <LegacyRedirect to={to} />,
          })),
          { path: '*', element: <NotFoundPage /> },
        ],
      },
    ],
  },
]
