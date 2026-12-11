import type { RouteObject } from 'react-router'
import { RedirectIfLoggedIn, RequireRole } from './auth/RequireRole'
import { Layout } from './components/Layout'
import { ADMIN_MENU, BUSINESS_MENU } from './components/menus'
import { AdminHomePage } from './pages/admin/AdminHomePage'
import { ApprovalDetailPage } from './pages/approvals/ApprovalDetailPage'
import { ApprovalsPage } from './pages/approvals/ApprovalsPage'
import { BrandProfilePage } from './pages/brand-profile/BrandProfilePage'
import { HomePage } from './pages/home/HomePage'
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
          { path: 'marka-profili', element: <BrandProfilePage /> },
          { path: 'projeler', element: <ProjectListPage /> },
          { path: 'projeler/yeni', element: <NewProjectPage /> },
          { path: 'projeler/:id', element: <ProjectDetailPage /> },
          { path: 'yayinlar', element: <PostsPage /> },
          { path: 'yayinlar/:id', element: <PostDetailPage /> },
          { path: 'onay-bekleyenler', element: <ApprovalsPage /> },
          { path: 'bildirimler', element: <NotificationsPage /> },
          { path: 'onay-bekleyenler/:id', element: <ApprovalDetailPage /> },
          { path: 'seriler', element: <SeriesListPage /> },
          { path: 'seriler/yeni', element: <SeriesFormPage /> },
          { path: 'seriler/:id', element: <SeriesDetailPage /> },
          { path: 'seriler/:id/duzenle', element: <SeriesFormPage /> },
          { path: 'sosyal-hesaplar', element: <SocialAccountsPage /> },
          { path: 'sosyal-hesaplar/geri-donus', element: <ConnectCallbackPage /> },
          { path: '*', element: <NotFoundPage /> },
        ],
      },
    ],
  },
]
