# OmniHealth Enterprise Frontend

> Production-ready, enterprise-grade healthcare demonstration UI built for tomorrow's project review. Demonstrates full Sprint 6 interoperability and federated EHR platform capabilities.

---

## 🌟 Overview & Highlights

This standalone frontend module provides an intuitive, high-performance web application designed after modern healthcare SaaS products (like Epic, Cerner, and Elation Health). It connects seamlessly to backend API endpoints (`/api/v1`) with intelligent fallback to rich clinical mock data if backend services are offline.

### 🎨 Key Architectural & Design Features
- **Modern Palette & Aesthetics**: Professional White, Blue, Light Gray color system with glassmorphism panels, minimal subtle gradients, rounded cards, and responsive spacing.
- **Dark Mode Support**: Seamless dark/light theme switching with instant `localStorage` persistence.
- **Global Search Modal (`Ctrl+K`)**: Instant multi-entity lookup searching across Patients (MRNs, MPI IDs), Doctors, Hospitals, and SOAP Records.
- **Slide-Over Notification Panel**: Real-time alerts for Critical Lab Results, HL7 Connector warnings, and Break-Glass Security events.
- **Highlighted Integration Engine**: Interactive multi-hospital connector telemetry (FHIR R4, REST API, SQL Direct, CSV batch ingestion) with live Connection Testing & Sync triggers.
- **Master Patient Index (MPI)**: Cross-hospital MRN mapping and confidence-scored MPI Merge Candidate detection.
- **PACS DICOM Medical Imaging**: Interactive radiology study viewer with zoom, contrast adjustment, slice navigation, and radiologist reports.
- **Clinical SOAP Notes & Lab Diagnostic Telemetry**: Longitudinal vitals, lab trend charts (Recharts), e-Prescribing roster, and OCR document processing status.
- **Innovation Hub Previews**: Professional preview cards for Sprint 8 (AI Intelligence Engine) and Sprint 9 (Research & Privacy Telemetry).

---

## 🛠️ Technology Stack

| Layer / Concern | Technology |
|---|---|
| **Framework & Build** | React 18 + Vite + TypeScript |
| **Routing** | React Router v7 |
| **API & Data Fetching** | TanStack React Query v5 + Axios |
| **Styling** | Tailwind CSS v4 + Vanilla CSS |
| **Icons & Visuals** | Lucide React Icons |
| **Charts & Graphs** | Recharts |
| **Form Handling** | React Hook Form |

---

## 🚀 How to Run the Frontend

### 1. Prerequisites
- **Node.js**: v18+ or v20+ (Node v25 used during development)
- **npm**: v9+ or v10+

### 2. Installation
Navigate into the `frontend` directory and install dependencies:
```bash
cd frontend
npm install
```

### 3. Start Development Server
Launch the Vite local development server:
```bash
npm run dev
```
The application will start at `http://localhost:5173`. Open this URL in your web browser.

### 4. Build for Production
To generate a minified production build:
```bash
npm run build
```
The built artifacts will be compiled into the `dist/` directory.

### 5. Preview Production Build
To preview the production bundle locally:
```bash
npm run preview
```

---

## 🔐 Credentials & Quick Access

For demonstration purposes during the review, the Login screen (`/login`) includes **One-Click Quick Access Presets**:

1. **Chief Medical Admin**: `alexandra.vance@central-health.org`
2. **Attending Physician**: `sarah.jenkins@stjude-health.org`

---

## 📁 Directory Structure

```
frontend/
├── dist/                      # Production build output
├── public/                    # Static assets
├── src/
│   ├── components/
│   │   ├── common/            # StatCard, Badge, Modal components
│   │   └── layout/            # Sidebar, Header, Breadcrumb, NotificationPanel, GlobalSearchModal, Layout
│   ├── context/               # AuthContext, ThemeContext, NotificationContext
│   ├── pages/                 # Login, Dashboard, Hospitals, Doctors, Patients, MedicalRecords,
│   │                          # Laboratory, Prescriptions, MedicalDocuments, MedicalImaging,
│   │                          # IntegrationEngine, AiModule, ResearchModule, Security, Settings
│   ├── services/              # apiClient (Axios), api (TanStack Query hooks), mockData (Clinical data)
│   ├── types/                 # TypeScript interfaces (Patient, Hospital, Doctor, SOAP, DICOM, Connector)
│   ├── App.tsx                # Route definitions & QueryClientProvider
│   ├── main.tsx               # Application entrypoint
│   └── index.css              # Tailwind imports & custom glassmorphism styles
├── package.json               # Node dependencies and scripts
├── tsconfig.json              # TypeScript root configuration
├── tsconfig.app.json          # TypeScript app compilation settings
└── vite.config.ts             # Vite build & alias configuration
```

---

## 🛡️ Backend Non-Interference Guarantee

This frontend module operates completely independently in `frontend/`. No backend files, database schemas, API routes, or core architecture have been altered or modified.
