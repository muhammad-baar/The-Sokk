# The Sokk

A marketplace where **sellers** run virtual shops and post products by category, **buyers** browse/chat/order, and sellers can also buy from each other.

This project has two parts, meant to run side by side:

```
the-sokk/
├── frontend/   React (Vite) — the UI you already saw, now talking to a real API
└── backend/    Flask — auth, database, real-time chat, image uploads
```

The **UI itself hasn't changed** — same olive/brass theme, same pages, same flows. What changed is *what powers it*: real accounts, a real database, and messages that sync live between users instead of living only in one browser tab.

---

## Stack

| Layer | Tech |
|---|---|
| Frontend | React + Vite, Tailwind CSS, `lucide-react` icons, `socket.io-client` |
| Backend | Python + Flask, Flask-SocketIO |
| Database | PostgreSQL via SQLAlchemy (ORM) |
| Auth | JWT (`Flask-JWT-Extended`) + bcrypt password hashing |
| Real-time chat | Flask-SocketIO (buyer↔seller chat, buyer↔rider delivery updates) |
| API style | REST (JSON), plus one multipart endpoint for image upload |
| Images | Uploaded to local disk on the backend server, served back over HTTP |

No payment/currency handling is included, as requested.

---

## Running it locally (VS Code)

Open the `the-sokk` folder in VS Code — you'll see `frontend/`, `backend/`, and this README. You need **two terminals** running at once (one per side).

### 1. Database

Get a Postgres database — either install Postgres locally, or grab a free one from [Neon](https://neon.tech) or [Supabase](https://supabase.com) in about a minute (either gives you a `DATABASE_URL` connection string).

### 2. Backend terminal

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # then fill in DATABASE_URL and JWT_SECRET_KEY

flask db init                   # first time only
flask db migrate -m "init"
flask db upgrade                # creates all the tables

python seed.py                  # optional — adds demo sellers/products so Home isn't empty
python run.py
```

The API is now running at `http://localhost:5000`.

> `flask db ...` needs `FLASK_APP=run.py` set. Either `export FLASK_APP=run.py` (macOS/Linux) / `set FLASK_APP=run.py` (Windows) before those commands, or add it to your `.env`.

### 3. Frontend terminal

```bash
cd frontend
npm install
cp .env.example .env     # VITE_API_URL should point at your backend, e.g. http://localhost:5000
npm run dev
```

Open the URL Vite prints (typically `http://localhost:5173`). Sign up, and you're using the real backend.

---

## Does this support multiple users at once?

Yes — that was the whole point of this change. A few concrete things make that true:

- **Separate accounts, real passwords.** Every signup is a row in Postgres with a bcrypt-hashed password. Two people can be logged in from two different browsers/devices at the same time, each with their own JWT session.
- **Shared data.** Products, orders, and chats all live in the same database, so a buyer in one browser sees a seller's new listing from another browser immediately (on next fetch/page load).
- **Live chat.** Flask-SocketIO pushes new messages to everyone in that conversation's "room" in real time — you don't need to refresh to see a reply.
- **Concurrency-safe ordering.** The order-placement logic runs inside a database transaction so two near-simultaneous requests don't corrupt state.
- **Enforced rules server-side.** "Buyer messages first," "seller can only reply after an order exists," "seller can only post in their own shop's categories" — all checked in the backend, not just hidden/shown in the UI. A user can't bypass these by tampering with the browser.

## What "big scale — thousands of users" actually needs beyond this

This backend is built the right way (hashed passwords, real DB, real-time layer, rate limiting), but a few things stand between "runs correctly" and "safely handles thousands of concurrent users in production":

1. **Deploy it somewhere real.** Right now this all runs on your machine. You'll want the backend on a real host (Render, Railway, Fly.io, a VPS) and the frontend built (`npm run build`) and deployed to something like Vercel/Netlify.
2. **A managed, production-grade Postgres**, not a laptop database — with backups and enough connections for your traffic (Neon/Supabase/RDS all handle this).
3. **Multiple backend processes.** Run the Flask app with `gunicorn --worker-class eventlet -w 1 run:app` (included as a `Procfile`) behind a process manager, and scale horizontally with a load balancer if traffic grows. Once you run more than one backend instance, Socket.IO needs a shared message broker (Redis) so real-time events reach users connected to a different instance — this isn't set up yet.
4. **Move uploaded images off local disk** to object storage (S3, Cloudflare R2, etc.) once you have more than one server, since local disk storage doesn't survive redeploys or scale across instances.
5. **HTTPS everywhere**, proper environment secret management (don't keep `.env` values lying around in plaintext on a shared server), and regular dependency updates.
6. **Basic operational stuff**: monitoring/error tracking (e.g. Sentry), database backups, and a staging environment to test changes before they hit real users.

None of this is urgent to *build the product* — it's what you'd tackle right before/as real traffic shows up. The current backend is a solid, correct foundation to build all of that on top of.

---

## API reference

All authenticated routes require `Authorization: Bearer <token>`.

### Auth
| Method | Path | Body |
|---|---|---|
| POST | `/auth/signup` | `{ name, email, password, role }` — role is `"buyer"` or `"seller"` |
| POST | `/auth/login` | `{ email, password }` |
| GET | `/auth/me` | — |

### Shops (seller only)
| Method | Path | Body |
|---|---|---|
| GET | `/shops/me` | — |
| POST | `/shops` | `{ name, categories: [...] }` |
| PATCH | `/shops/me/categories` | `{ categories: [...] }` |

### Products
| Method | Path | Notes |
|---|---|---|
| GET | `/products?category=Electronics&limit=40&offset=0` | public |
| GET | `/products/shop/:shopId` | public |
| POST | `/products` | seller only, **multipart/form-data**: `name, price, weight, category, image` (file, optional) |
| DELETE | `/products/:id` | seller only, must own it |

### Likes
| Method | Path |
|---|---|
| GET | `/likes/me` |
| POST | `/likes/:productId` |
| DELETE | `/likes/:productId` |

### Orders
| Method | Path | Body |
|---|---|---|
| GET | `/orders/me` | — |
| POST | `/orders` | `{ productId }` |
| PATCH | `/orders/:id/received` | — |
| GET / POST | `/orders/:id/messages` | rider chat |

### Chats
| Method | Path | Body |
|---|---|---|
| GET | `/chats/mine` | — |
| POST | `/chats` | `{ productId }` — buyer only |
| GET / POST | `/chats/:id/messages` | `{ text }` on POST — blocked for sellers until an order exists |

### Real-time (Socket.IO)

Connect with `io(url, { auth: { token } })`, then:
- `socket.emit("chat:join", chatId)` → receive `message:new`
- `socket.emit("order:join", orderId)` → receive `rider-message:new`
