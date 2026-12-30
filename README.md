# Support Tickets Management System

A backend API for managing customer support tickets, built with **FastAPI**, **PostgreSQL**, and **Python**.

The system automatically classifies support tickets by category and priority, manages user authentication and authorization, and supports asynchronous event publishing.

## Features

### Ticket Management
- Full CRUD operations for support tickets.
- Bulk ticket creation.
- Automatic ticket classification by category and priority.
- Ticket filtering and pagination.
- Ticket status history tracking.
- Image upload support for ticket classification.
- Ticket ownership: users can access only their own tickets.

### Authentication and Authorization
- User registration and login.
- Password hashing for secure password storage.
- JWT-based authentication.
- Redis-backed session management.
- Token revocation on logout.
- Role-based access control (RBAC).
- Different permissions for regular users, support agents, and administrators.
- Inactive user protection.

### System Architecture
- FastAPI for REST API development.
- SQLAlchemy for database operations.
- PostgreSQL for persistent data storage.
- Redis for caching and session management.
- RabbitMQ for asynchronous event publishing.
- gRPC for communication with the classification service.
- Pydantic for data validation and serialization.
- Alembic for database migrations.
- Docker Compose for containerized development.
- Kubernetes configuration for deployment.

### Testing and Code Quality
- Automated tests using pytest.
- Authentication and authorization tests.
- Ticket management and ownership tests.
- Cache and event tests.
- Classifier and image upload tests.
- Rate limiting and retry mechanism tests.
- Ruff for code quality and linting.

## Architecture and Design Decisions

### 1. Separation of Responsibilities

The application separates HTTP handling, business logic, data access, classification, and infrastructure services.

- **Routers:** Handle incoming HTTP requests and responses.
- **TicketService:** Contains ticket-related business logic.
- **Classifier:** Handles ticket category and priority prediction.
- **Database layer:** Manages database connections and persistence.
- **Cache:** Handles caching and invalidation.
- **Event Publisher:** Publishes system events.
- **Authentication layer:** Handles JWT validation and user permissions.

This separation makes the application easier to maintain, test, and extend.

### 2. Pluggable Classification

The system uses a common classifier abstraction, `BaseClassifier`, allowing different classification implementations to be used without changing the ticket business logic.

The classification process supports text-based classification and image-assisted classification.

The gRPC-based classifier allows the classification functionality to run as a separate service.

### 3. Authentication and Session Management

JWT is used to authenticate API requests.

Redis stores active session information, allowing the system to revoke tokens during logout.

The authentication process fails securely when Redis is unavailable, preventing requests from being authenticated without validating their sessions.

### 4. Caching Strategy

Redis is used to cache ticket data and reduce unnecessary database queries.

Cached ticket data is invalidated when a ticket is updated or deleted to prevent stale results.

### 5. Asynchronous Events

The system publishes events such as:

- `ticket.created`
- `ticket.closed`

RabbitMQ supports asynchronous communication between application components, reducing direct dependencies between them.

## SOLID Principles

The project applies the SOLID principles to improve maintainability, flexibility, and testability.

### 1. Single Responsibility Principle (SRP)

A class or module should have one main responsibility.

**Examples in this project:**
- Routers handle HTTP requests.
- `TicketService` handles ticket business logic.
- Classifier implementations handle ticket classification.
- Session stores handle authentication session management.

Each component has a clearly defined responsibility.

### 2. Open/Closed Principle (OCP)

Software components should be open for extension but closed for unnecessary modification.

**Example:**

`TicketService` depends on the `BaseClassifier` abstraction rather than a specific classifier implementation.

New classification strategies can be introduced without rewriting the ticket service.

### 3. Liskov Substitution Principle (LSP)

Objects of a derived implementation should be usable wherever their base abstraction is expected.

**Example:**

Different classifier implementations can be used through the `BaseClassifier` interface, provided they follow its expected behavior and method contract.

### 4. Interface Segregation Principle (ISP)

Components should depend on small, focused interfaces rather than large interfaces containing unrelated methods.

**Examples:**

The project uses separate abstractions for:
- `BaseClassifier`
- `Cache`
- `EventPublisher`
- `SessionStore`

Each abstraction provides only the operations needed by its consumers.

### 5. Dependency Inversion Principle (DIP)

High-level business logic should depend on abstractions rather than concrete infrastructure implementations.

**Example:**

`TicketService` receives its classifier, cache, and event publisher through its constructor.

This allows different implementations to be injected, including no-operation implementations such as `NoopCache` and `NoopPublisher`.

It also makes unit testing easier because dependencies can be replaced with test doubles.

## Project Setup

### Requirements

- Python 3.10 or later.
- Docker and Docker Compose (for containerized execution).
- Git.

### Run Locally

Create and activate a virtual environment:

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -e ".[dev]"
```

Configure the required environment variables before running the application.

Start the API:

```bash
uvicorn app.main:app --reload
```

Open the interactive API documentation:

http://127.0.0.1:8000/docs

### Run with Docker Compose

Make sure the required environment variables are configured in your local `.env` file.

Build and start the services:

```bash
docker compose up -d --build
```

The Docker environment includes the API and its supporting services, including PostgreSQL, Redis, RabbitMQ, and the classification service.

Open the API documentation:

http://127.0.0.1:8001/docs

Stop the containers:

```bash
docker compose down
```

Database data is preserved in the configured Docker volume.

## Running Tests

Run the complete test suite:

```bash
python -m pytest -v
```

Run code quality checks:

```bash
python -m ruff check .
```

## Project Goals

The main goal of this project is to demonstrate the development of a modular, maintainable, and testable backend system using modern Python technologies.

It combines REST API development, authentication, authorization, automated classification, caching, asynchronous messaging, containerization, and automated testing in one application.

## Future Improvements

The current system provides ticket management, authentication, authorization, automated classification, caching, asynchronous event publishing, and containerized deployment.

The following improvements are planned for future versions to enhance security, reliability, scalability, and maintainability.

### 1. Security

- Protect Kubernetes Secrets using dedicated solutions such as Sealed Secrets, HashiCorp Vault, or cloud secret managers instead of relying only on Base64 encoding.
- Introduce refresh tokens and a secure JWT key rotation mechanism.
- Apply rate limiting to login attempts to reduce brute-force attacks.
- Enable HTTPS/TLS through a Kubernetes Ingress controller.
- Improve rate limiting by applying user-based limits instead of relying only on IP addresses.

### 2. Reliability

- Implement the **Transactional Outbox Pattern** to prevent event loss if the application fails after committing a database transaction but before publishing the corresponding event.
- Introduce **Idempotent Consumers** to prevent duplicate message processing.
- Add a **Circuit Breaker** around classifier service calls to handle repeated failures more gracefully.
- Implement a Dead Letter Queue (DLQ) reprocessing mechanism.
- Improve gRPC load balancing to distribute requests across multiple classifier instances instead of relying on a single connection target.

### 3. Scalability

- Deploy RabbitMQ as a cluster for improved availability and throughput.
- Introduce PostgreSQL read replicas to distribute database read operations.
- Configure Kubernetes Horizontal Pod Autoscaling (HPA) to scale application instances based on resource utilization.
- Improve bulk request processing and rate-limiting policies as the system grows.

### 4. Data Management

- Store uploaded images in object storage solutions such as Amazon S3 or MinIO instead of relying only on in-memory image processing.
- Introduce Soft Delete to preserve deleted ticket records when required.
- Extend audit logging to track important user actions and system changes.
- Add a dedicated category for damaged products instead of classifying such tickets as `general`.

### 5. AI and Classification

- Train a dedicated classification model using real support tickets and labeled images instead of relying on zero-shot classification.
- Explore LLM-based text classification to improve understanding of complex customer requests.
- Evaluate classification performance using measurable metrics such as accuracy, precision, recall, and F1-score.

### 6. Quality and Operations

- Introduce GitHub Actions to automatically run `pytest`, `mypy`, and `ruff` on every Pull Request.
- Expand automated integration testing using real PostgreSQL and Redis instances, for example through Testcontainers.
- Implement structured JSON logging for easier log analysis.
- Add Prometheus metrics for monitoring application and infrastructure performance.
- Introduce OpenTelemetry for distributed tracing across services.
- Improve Docker security through non-root containers and multi-stage builds.
- Separate Kubernetes liveness and readiness probes for better health monitoring.

These improvements represent potential next steps rather than existing system capabilities.
