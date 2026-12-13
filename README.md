# Text Forum Application

A collaborative Flask text forum using SQLite locally or PostgreSQL on Neon, with user authentication and an admin dashboard.

## Project Overview

This text forum is built in three main components:

| Component | Developer | Features |
|-----------|-----------|----------|
| **Authentication & Admin** | @Snail | Login/signup, password management, user administration, post moderation |
| **Feed & Discovery** | @[Placeholder] | Main feed display, sorting, filtering, search |
| **User Profiles** | @sharknado | Profile page, username/password editing, user post display |

## Architecture

```
cse108final/
├── app.py                 # Main Flask application (Snail's work)
├── requirements.txt       # Python dependencies
├── templates/            # HTML templates
│   ├── base.html         # Base template with navigation
│   ├── index.html        # Home page (placeholder)
│   ├── login.html        # Login form
│   ├── signup.html       # Registration form
│   ├── profile.html      # User profile (Sharknado's work)
│   ├── settings.html     # User settings/password change (Snail's work)
│   ├── admin_dashboard.html   # Admin stats & quick actions
│   ├── admin_users.html       # User management
│   ├── admin_posts.html       # Post moderation
│   ├── 404.html          # Error pages
│   └── 500.html
├── static/
│   └── style.css         # Styling
└── instance/forum.db    # Local SQLite database (auto-created)
```

## Database Schema

The app uses SQLAlchemy ORM with three main models:

### User
```python
- id: Primary key
- username: Unique, 3+ chars (required)
- email: Unique (required)
- password_hash: Hashed with Werkzeug
- is_admin: Boolean (default False)
- created_at / updated_at: Timestamps
- Relationships: posts (cascade delete), comments (cascade delete)
```

### Post
```python
- id: Primary key
- title: 200 char max
- content: Text content
- user_id: Foreign key to User
- created_at / updated_at: Timestamps
- Relationships: comments (cascade delete)
```

### Comment
```python
- id: Primary key
- content: Text comment
- user_id: Foreign key to User
- post_id: Foreign key to Post
- created_at / updated_at: Timestamps
```

## Setup & Local Development

### Prerequisites
- Python 3.8+
- pip

### Installation

1. **Clone the repository:**
   ```bash
   git clone <repo-url>
   cd cse108final
   ```

2. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```

   Existing SQLite databases are updated automatically to add the profile
   picture columns. Back up `instance/forum.db` before upgrading.

5. **Access the application:**
   - Open `http://localhost:5000` in your browser
   - Default admin account:
     - **Username:** `admin`
     - **Password:** `admin123` (local SQLite only; change it immediately)

### Environment Variables

Flask's CLI can load a `.env` file when `python-dotenv` is installed. Alternatively,
set environment variables in your shell:

```env
SECRET_KEY=your-secret-key-here
FLASK_ENV=development
DATABASE_URL=sqlite:///forum.db
```

## Features by Component

### ✅ Snail's Work (Authentication & Admin)

**Completed:**
- User registration with validation (username 3+, password 6+, email unique)
- Secure login with password hashing
- Logout functionality
- Password change endpoint (`/settings`)
- Username change endpoint (`/settings`)
- Admin dashboard (`/admin`) with statistics
- User management (`/admin/users`):
  - View all users with pagination
  - Delete users
  - Toggle admin status
- Post moderation (`/admin/posts`):
  - View all posts with pagination
  - Delete posts
- Authentication decorators (`@login_required`, `@admin_required`)
- Flash message system with categories
- Responsive Bootstrap UI

**Files:**
- `app.py` - Core app logic, auth routes, admin routes, models
- `templates/base.html` - Navigation and layout
- `templates/login.html` - Login form
- `templates/signup.html` - Registration form
- `templates/settings.html` - Password and username change
- `templates/admin_dashboard.html` - Admin overview
- `templates/admin_users.html` - User management interface
- `templates/admin_posts.html` - Post moderation interface

---

### 🔄 Placeholder's Work (Feed & Discovery)

**To Implement:**
- Main feed endpoint (`GET /feed` or expand `GET /`)
- Display all posts with post card components
- Sorting options:
  - By date (newest/oldest)
  - By popularity (comment count, etc.)
- Filtering:
  - By author/username
  - By date range
  - By keyword in title/content
- Search functionality
- Pagination for posts
- Display comment count on each post

**Integration Points:**
- Extend `index.html` or create `feed.html` template
- Use Post and Comment models from `app.py`
- Add routes in `app.py`:
  ```python
  @app.route('/feed', methods=['GET'])
  def feed():
      # Your feed logic here
      pass
  ```
- Leverage existing models:
  - `Post.query.filter_by(...).order_by(...)`
  - `Post.query.paginate(page, per_page)`
  - `Comment` for counting replies

**Suggested Database Queries:**
```python
# Get posts ordered by date
posts = Post.query.order_by(Post.created_at.desc()).paginate(page=1, per_page=20)

# Filter by author
posts = Post.query.filter_by(user_id=user_id).all()

# Search in title/content
posts = Post.query.filter(
    (Post.title.ilike(f'%{query}%')) | 
    (Post.content.ilike(f'%{query}%'))
).all()

# Sort by comment count (requires join)
from sqlalchemy import func
posts = Post.query.outerjoin(Comment).group_by(Post.id)\
    .order_by(func.count(Comment.id).desc())
```

---

### 👤 Sharknado's Work (User Profiles)

**To Implement:**
- Profile page (`/profile` - basic template exists)
- Display user's own posts
- Username change form integration (endpoint exists, form in settings)
- Password change form integration (endpoint exists, form in settings)
- Bonus: Profile picture upload/display

**Current Status:**
- Route `/profile` exists (Snail's work)
- Settings route for password/username changes exists
- Templates partially complete

**What to Add:**
- Enhance `profile.html` template:
  - Add "Edit Profile" button linking to settings
  - Display user stats (post count, member since, etc.)
  - Improve post display formatting
  - Add bonus features (profile picture, bio)
- Create edit profile modal or dedicated page
- Ensure username/password endpoints are fully functional (they are!)

**Integration Points:**
- Endpoints already exist:
  - `GET /profile` - View profile
  - `POST /settings` with `action=change_password` - Change password
  - `POST /settings` with `action=update_username` - Change username
- Use existing `profile.html` and `settings.html` templates
- Leverage User model relationships: `user.posts`

---

## API Routes Reference

### Authentication Routes
| Method | Route | Auth | Description |
|--------|-------|------|-------------|
| GET/POST | `/signup` | No | User registration |
| GET/POST | `/login` | No | User login |
| GET | `/logout` | Yes | User logout |

### User Routes
| Method | Route | Auth | Description |
|--------|-------|------|-------------|
| GET | `/profile` | Yes | View own profile |
| GET/POST | `/settings` | Yes | Change password/username |

### Admin Routes
| Method | Route | Auth | Description |
|--------|-------|------|-------------|
| GET | `/admin` | Admin | Dashboard with stats |
| GET | `/admin/users` | Admin | List all users (paginated) |
| POST | `/admin/users/<id>/delete` | Admin | Delete user |
| POST | `/admin/users/<id>/toggle-admin` | Admin | Toggle admin status |
| GET | `/admin/posts` | Admin | List all posts (paginated) |
| POST | `/admin/posts/<id>/delete` | Admin | Delete post |

### Public Routes
| Method | Route | Auth | Description |
|--------|-------|------|-------------|
| GET | `/` | No | Home/index page |

---

## Form Post Actions

The settings page uses `action` parameter for form submission:

```html
<form method="POST" action="/settings">
    <input type="hidden" name="action" value="change_password">
    <!-- password fields -->
</form>

<form method="POST" action="/settings">
    <input type="hidden" name="action" value="update_username">
    <!-- username field -->
</form>
```

Handle in route:
```python
@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'change_password':
            # Handle password change
        elif action == 'update_username':
            # Handle username change
```

---

## Deployment to Render

This setup starts with an **empty** PostgreSQL database; it does not copy local
SQLite data. Neon retains data when the Render web service restarts, subject to
Neon's plan limits and policies.

1. Create a project at [Neon](https://neon.com/). Copy its **pooled** Postgres
   connection string, including the SSL parameters. Treat it as a password:
   don't commit it or share it in chat.
2. Commit and push your app changes to GitHub.
3. In [Render](https://dashboard.render.com/), create a **Blueprint** from the
   GitHub repository. The included `render.yaml` configures the free web service
   and generates `SECRET_KEY`. When prompted, enter the Neon connection string
   for `DATABASE_URL`. Deploy the Blueprint.
4. Open the Render service URL and sign up for an account. The application
   creates missing tables on the first request.
5. To make that account an admin, run these commands **locally**, using the same
   Neon connection string and the username you registered:

   ```powershell
   python -m pip install -r requirements.txt
   $env:DATABASE_URL = Read-Host "Paste the Neon connection string"
   python -m flask --app app promote-admin YOUR_USERNAME
   Remove-Item Env:DATABASE_URL
   ```

   Log out and back in on the website to refresh the admin navigation. The
   connection string is sensitive and will be visible in the terminal while
   pasted; keep the terminal private. Never run `setup.py` against Neon.

SQLite is still the default when `DATABASE_URL` is unset and no Neon
`.env.local` file is present. If the Neon CLI linked this project, the app
loads `.env.local` automatically; an explicitly set `DATABASE_URL` takes
precedence. `db.create_all()`
creates missing tables but does not migrate existing tables after model changes.
Keep backups and use migrations for later schema changes.

**Security:** This project does not yet have CSRF protection or login rate
limiting. It is not hardened for a public production deployment.

---

## Development Notes

### For All Team Members

- **Database Changes:** Missing tables are created automatically; existing tables require migrations.
- **Adding New Routes:** Follow the existing pattern and add appropriate decorators
- **Templates:** Extend `base.html` to maintain consistent navigation and styling
- **Testing:** Use `python app.py` to run locally and test

### Session Management

User login state is stored in Flask's signed client-side session cookie:
```python
session['user_id'] = user.id
session['username'] = user.username
session['is_admin'] = user.is_admin
```

Access in templates:
```html
{% if session.user_id %}
    <!-- User is logged in -->
{% endif %}
```

### Database Queries

Always use the SQLAlchemy ORM:

```python
# Create
user = User(username='test', email='test@example.com')
user.set_password('password')
db.session.add(user)
db.session.commit()

# Read
user = User.query.filter_by(username='test').first()
user = User.query.get(1)

# Update
user.username = 'newname'
db.session.commit()

# Delete
db.session.delete(user)
db.session.commit()
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "No module named 'flask'" | Run `pip install -r requirements.txt` |
| Database locked error | Stop other database writers and try again; back up the database before troubleshooting |
| Cannot connect to database | Ensure `forum.db` file has write permissions |
| Login doesn't work | Make sure user exists and password is correct |
| Admin routes return 403 | User must have `is_admin = True` in database |

---

## Code Style

- Follow PEP 8 for Python
- Use descriptive variable and function names
- Add docstrings for complex functions
- Keep templates simple and use Bootstrap classes for styling

---

## Security Reminders

✅ **What we're doing right:**
- Password hashing with Werkzeug
- SQL injection protection with SQLAlchemy ORM
- Signed session cookies

⚠️ **For production:**
- Change `SECRET_KEY` to a random string
- Add CSRF protection to forms
- Add rate limiting for login attempts
- Set secure session cookies

---

## Git Workflow

Each team member should:

1. Create a feature branch for their component:
2. Make commits with clear messages
3. Push to GitHub
4. Create a Pull Request for review

---
