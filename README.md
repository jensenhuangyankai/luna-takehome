# Luna Social Discovery Prototype

Full-stack exploration space for the Luna take-home. The brief is to prototype a social discovery experience where users scroll through a TikTok-style feed of venues, see which friends are also down to go, and invite people directly. The app is scoped for 72 hours, so the repository is organized to let the frontend, backend, and AI-powered recommendation agent evolve in parallel.

## Repository Layout

```
├── backend/              # FastAPI service (Supabase-powered) – to be expanded
├── content.pdf           # Original brief
├── frontend/             # iOS app workspace
│   ├── frontend.xcodeproj
│   ├── frontend/         # SwiftUI sources (App, Features, Models, DesignSystem)
│   ├── frontendTests/
│   └── frontendUITests/
└── README.md
```

### Frontend (SwiftUI + MVVM + Networking)

- **Entry point:** `LunaExplorerApp` injects a shared `FeedViewModel` and renders `RootTabView`.
- **Navigation shell:** `RootTabView` provides Explore / Saved / Profile tabs so the UX can grow without restructuring.
- **Design system:** `DesignSystem/` contains gradients, avatar stack, pill filters, and CTA buttons reused across views.
- **Feed feature:** `Features/Feed` renders a TikTok-style, full-screen vertical pager powered by `ShortFormMedia`. Each card now streams data from the FastAPI backend (`GET /api/feed`) via `LunaAPIClient`, auto-detects YouTube IDs (proxied to avoid error 153), and keeps videos in sync with scroll position.
- **Backend explorer:** The Profile tab now surfaces `BackendExplorerView`, a diagnostics surface that calls every backend route (health, feed, places, videos, recommendations, interests, invites, posts, reservations) so you can verify data and trigger sample writes.
- **Networking:** `Networking/` houses `LunaAPIClient`, Codable DTOs mirroring the FastAPI schema, request helpers, and JSON config. The client is reused across feed + diagnostics.
- **Supabase Auth + Profile Capture:** `Auth/` contains `SessionManager`, `AuthView`, `CreateProfileView`, and helpers patterned after Supabase’s Swift tutorial ([docs](https://supabase.com/docs/guides/getting-started/tutorials/with-swift)). Users sign in with email/password, then immediately complete a profile (display name, username, avatar, bio, neighborhood) that’s stored in `public.profiles` and uploaded to the `avatars` storage bucket.

### Backend (Python + Supabase)

- Backend folder already includes the FastAPI skeleton, Supabase client helper, and routing surface. Recommendation logic, agents, and DB calls will live under `services/` and `agents/`.
- Supabase SQL schema + pgvector setup is tracked via the Supabase SQL editor; scripts to hydrate data will live under `backend/scripts`.

### Coding Agent Usage

This frontend scaffold was produced with the assistance of an AI coding agent (ChatGPT/GPT-5.1 Codex inside Cursor). Subsequent agent usage will be logged in this README as additional sections.

## Getting Started

### Frontend

1. `cd frontend`
2. Open `frontend.xcodeproj` in Xcode (double-click or `xed frontend.xcodeproj`).
3. Add the [`supabase-swift`](https://github.com/supabase/supabase-swift) package dependency (File ▸ Add Packages…) and set the Minimum iOS to 17 if prompted.
4. Update `AppConstants.supabaseURLString`, `AppConstants.supabaseAnonKey`, and ensure a public Storage bucket named `avatars` exists (or update `supabaseAvatarBucket`).
5. Launch the `frontend` target (macOS or iOS). When logged out you’ll see the Supabase-powered AuthView; after authentication, new users complete the Create Profile flow (avatar upload + metadata) before entering the Explore tab. Once authenticated, the feed streams vertical video cards from `http://localhost:8000/api/feed?user_id=<session>` and the Profile tab (Backend Explorer) exercises every backend route.

### Supabase Auth Flow

The login experience follows Supabase’s official Swift tutorial ([docs](https://supabase.com/docs/guides/getting-started/tutorials/with-swift)):

- `SessionManager` boots a shared `SupabaseClient`, listens to `authStateChanges`, and exposes the current user UUID + profile metadata to the app shell.
- `AuthView` implements a segmented email/password UI (Sign In vs Sign Up) using `supabase.auth.signIn` and `supabase.auth.signUp`. No deep-links are required—credentials are exchanged directly with Supabase.
- After Supabase returns a session, `CreateProfileView` appears until a row exists in `public.profiles`. The view uploads avatars to Supabase Storage (`avatars/<userId>.jpg`), upserts profile metadata via the Supabase client, and only then routes users to `RootTabView`.
- `LunaExplorerApp` gates navigation: authenticated users see `RootTabView`, while unauthenticated users remain on `AuthView`. Signing out from the Backend Explorer tab calls `supabase.auth.signOut()`.
- `FeedViewModel` receives live user IDs so feed, interest toggles, invites, and diagnostics hit the FastAPI backend with an authenticated Supabase identity.

### Backend

1. `cd backend`
2. Create a virtual environment, install `requirements.txt`, and configure Supabase credentials.
3. Run `uvicorn app.main:app --reload`.

### Next Steps

- Connect Supabase auth tokens to the backend so FastAPI can verify requests server-side.
- Ship the recommendation endpoints (`/recommend/places`, `/recommend/people`) plus AI reservation agent contract.
- Extend the SwiftUI app with richer profile surfacing (e.g., editing existing profiles, social graph browsing) and add DM-style invite confirmations.

