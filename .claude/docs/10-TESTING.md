# Waypoint Visibility Dashboard - Testing Strategy

## Testing Pyramid

- **Unit (70%)**: pytest (Python) + vitest (TypeScript) - isolated, fast, mocked dependencies
- **Integration (20%)**: pytest + httpx (TestClient) for FastAPI endpoints - real DB (test container), real auth mocks
- **E2E (10%)**: Playwright - full browser workflow (login → dashboard → create workstream → verify risk detection)

**Coverage target**: 80% across all layers.

## Key Test Scenarios

### Unit Tests (Backend - Python)

#### Auth
- [ ] JWT token generation and validation
- [ ] JWT expiry handling
- [ ] SAML response parsing and user creation
- [ ] Invalid token rejection (malformed, expired, wrong signature)
- [ ] User role extraction from SAML attributes

#### Models & Schema
- [ ] Workstream status transitions (valid state machine)
- [ ] Milestone miss_probability schema validation
- [ ] RiskFlag severity enum validation
- [ ] StatusEntry progress_percentage bounds (0-100)
- [ ] Pydantic schema coercion (string to date, string to uuid)

#### AI Service
- [ ] Claude API call construction (proper schema format)
- [ ] Response parsing and validation
- [ ] Prompt injection sanitization (strip script tags, control chars)
- [ ] PII stripping from Claude output (email, phone, SSO ID)
- [ ] Retry logic with exponential backoff
- [ ] Token budget tracking (mock Claude API, verify token limits)

#### Business Logic
- [ ] Health score calculation (formula validation)
- [ ] Milestone miss probability thresholds
- [ ] Risk auto-resolution (status entry mentions blocker → risk resolved)
- [ ] Workstream auto-status transitions (progress >= 100% → suggest COMPLETE)

### Unit Tests (Frontend - TypeScript)

#### Components
- [ ] Button variants render correctly (primary, secondary, danger, ghost)
- [ ] WorkstreamCard displays health indicator color based on props
- [ ] Badge renders correct severity color (critical: red, high: orange, etc.)
- [ ] RiskList filters risks by `is_active` prop
- [ ] MilestoneItem renders overdue state when target_date < today

#### Hooks
- [ ] useWorkstreams fetches and caches data
- [ ] useWorkstreams refetch interval (configurable, default 30s)
- [ ] useAuth returns user and token from localStorage
- [ ] useAuth logout clears token and redirects
- [ ] useFetch handles 401 responses (clear auth, redirect to login)

#### API Client (lib/api.ts)
- [ ] Axios instance configured with base URL, headers
- [ ] Request interceptor adds JWT token from cookie
- [ ] Response interceptor handles 401 → redirect to login
- [ ] Rate limit error (429) shows user-friendly message
- [ ] Error responses parsed into standard format

#### Utilities
- [ ] Date formatting (format milestone target_date as "Apr 15, 2026")
- [ ] Health color mapper (progress % → green/yellow/red)
- [ ] Risk severity comparator (for sorting)

### Integration Tests (FastAPI)

#### Auth Endpoints
- [ ] POST `/api/v1/auth/login` redirects to SWA SSO provider
- [ ] GET `/api/v1/auth/saml-callback` with valid SAML response → sets JWT cookie
- [ ] GET `/api/v1/auth/saml-callback` with invalid signature → 400 error
- [ ] POST `/api/v1/auth/refresh` with valid JWT → returns 200
- [ ] POST `/api/v1/auth/refresh` with expired JWT → 401
- [ ] POST `/api/v1/auth/logout` clears cookie

#### Workstream Endpoints
- [ ] GET `/api/v1/workstreams` returns list, pagination works
- [ ] GET `/api/v1/workstreams?status=at_risk` filters by status
- [ ] GET `/api/v1/workstreams/{id}` returns single workstream
- [ ] POST `/api/v1/workstreams` (admin only) creates workstream, returns 201
- [ ] PUT `/api/v1/workstreams/{id}` (lead or admin) updates status
- [ ] GET `/api/v1/workstreams/{id}` without auth → 401

#### Status Entry Endpoints
- [ ] POST `/api/v1/workstreams/{id}/status-entries` (lead only) creates entry
- [ ] POST auto-calculates workstream health after entry creation
- [ ] GET `/api/v1/workstreams/{id}/status-entries?page=1` returns paginated list
- [ ] Invalid progress_percentage (e.g., 150) → 400 error

#### Risk Endpoints
- [ ] POST `/api/v1/workstreams/{id}/risks` (lead only) creates risk
- [ ] PATCH `/api/v1/workstreams/{id}/risks/{id}` sets is_active=false → resolved_at=now()
- [ ] GET `/api/v1/workstreams/{id}/risks?is_active=true` filters by active
- [ ] Auto-detected risks have `detected_by='ai_detection'`

#### Milestone Endpoints
- [ ] POST `/api/v1/workstreams/{id}/milestones` creates milestone
- [ ] Cannot set target_date before workstream start_date → 400
- [ ] PATCH `/api/v1/workstreams/{id}/milestones/{id}` sets status=complete, actual_completion_date=now()
- [ ] Overdue milestones visible in GET response

#### AI Integration
- [ ] POST `/api/v1/workstreams/summarize` calls Claude API
- [ ] Response is cached in Redis (verify cache hit on 2nd request within 1 hour)
- [ ] Mock Claude API returns valid JSON → parsed and validated
- [ ] Mock Claude API returns malformed JSON → fallback response (summary="Unable to generate")
- [ ] PII stripping removes emails from Claude output
- [ ] Claude API timeout (>30s) → return cached or empty summary

### E2E Tests (Playwright)

#### Login Flow
- [ ] User navigates to `/login` → redirects to SWA SSO
- [ ] Successful SAML response → redirects to `/dashboard`
- [ ] JWT cookie is set and persists across page reloads

#### Dashboard View
- [ ] 5 workstream cards render with correct health colors
- [ ] Clicking workstream card → navigates to detail page
- [ ] Executive summary text is visible and readable
- [ ] Recent activities feed shows latest status entries

#### Workstream Detail Flow
- [ ] Click "New Status" → modal opens
- [ ] Submit status update → card updates with new progress %
- [ ] Health indicator color updates after status submit
- [ ] Click "New Risk" → modal opens
- [ ] Submit risk → risk appears in risk list with correct severity color

#### Milestone Management
- [ ] Click milestone → detail view or edit modal opens
- [ ] Mark milestone complete → status changes, date updates
- [ ] Create milestone with past target_date → "Overdue" badge visible

#### Admin Features (if logged in as admin)
- [ ] Navigate to `/settings`
- [ ] Create new workstream → appears in dashboard
- [ ] Assign workstream lead → updated in dropdown

---

## CI/CD Pipeline

```yaml
# GitHub Actions workflow

stages:
  - test:
      backend: pytest with coverage (80% threshold)
      frontend: vitest with coverage (80% threshold)
  - lint:
      backend: ruff (linter) + black (formatter)
      frontend: eslint + prettier
  - typecheck:
      backend: mypy (Python type checker)
      frontend: tsc (TypeScript compiler)
  - build:
      backend: docker build
      frontend: npm run build (Vite)
  - e2e:
      run: playwright tests (full browser automation)
  - deploy:
      trigger: On main branch push
      target: AWS ECS + CloudFront
```

---

## Test Data & Fixtures

### Pytest Fixtures (conftest.py)

```python
@pytest.fixture
def db_session():
    # In-memory SQLite for fast tests
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    yield SessionLocal()

@pytest.fixture
def test_user():
    return User(
        id=uuid.uuid4(),
        sso_id="test@swa.com",
        email="test@swa.com",
        name="Test User",
        role="viewer"
    )

@pytest.fixture
def test_workstream(test_user):
    return Workstream(
        id=uuid.uuid4(),
        name="Test Stream",
        owner_id=test_user.id,
        status="active",
        current_health="green",
        start_date=date.today(),
        target_completion_date=date.today() + timedelta(days=30)
    )
```

### Mock Claude API

```python
@pytest.fixture
def mock_claude():
    with patch("app.services.ai_service.client") as mock:
        mock.messages.create.return_value = MagicMock(
            content=[MagicMock(text=json.dumps({
                "summary": "All systems nominal.",
                "key_risks": [],
                "recommendations": [],
                "confidence_score": 0.95
            }))]
        )
        yield mock
```

---

## Running Tests Locally

```bash
# Backend
cd backend
pytest                           # Run all tests
pytest -v                        # Verbose output
pytest --cov=app --cov-report=html  # Coverage report
pytest -k "test_auth"            # Run specific test function
pytest tests/test_auth.py        # Run tests in file

# Frontend
cd frontend
npm run test                     # Run vitest
npm run test:ui                  # Open test UI
npm run test:coverage            # Coverage report

# E2E
npx playwright test              # Run all tests
npx playwright test --ui         # Interactive mode
npx playwright show-report       # View HTML report
```
