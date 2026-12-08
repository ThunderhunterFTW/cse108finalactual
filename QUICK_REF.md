# Quick Reference Guide

## Routes Overview

### Authentication (No login required)
- `GET /` - Home/index page
- `GET/POST /signup` - Sign up form
- `GET/POST /login` - Login form
- `GET /logout` - Logout

### User Routes (Login required)
- `GET /profile` - View your profile
- `GET/POST /settings` - Change password/username

### Admin Routes (Admin login required)
- `GET /admin` - Dashboard with stats
- `GET /admin/users` - Manage all users
- `POST /admin/users/<id>/delete` - Delete user
- `POST /admin/users/<id>/toggle-admin` - Make/remove admin
- `GET /admin/posts` - Manage all posts
- `POST /admin/posts/<id>/delete` - Delete post

---

## Quick Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Initialize database
python setup.py

# Run locally
python app.py

# Access at
http://localhost:5000

# Reset admin password
python -c "from app import app, db, User; \
ctx = app.app_context(); ctx.push(); \
u = User.query.filter_by(username='admin').first(); \
u.set_password('admin123'); db.session.commit(); \
print('Admin password reset to admin123')"
```

---

## Form Validation Rules

| Field | Rules |
|-------|-------|
| Username | Min 3 chars, unique |
| Email | Valid email format, unique |
| Password | Min 6 chars |
| Post Title | Max 200 chars |
| Content | No max length (text field) |

---

## Default Admin Account
- **Username:** `admin`
- **Password:** `admin123`
- **Action:** Change immediately after first login!

---

## Development Team Tasks

### Snail ✅ (COMPLETE)
- Authentication system
- Password hashing
- Login/signup forms
- Admin dashboard
- User management
- Post moderation
- Settings page

### Placeholder (IN PROGRESS)
- Main feed display
- Post sorting/filtering
- Search functionality
- Pagination

### Sharknado (IN PROGRESS)
- Profile page enhancement
- User stats
- Profile picture (bonus)
- Bio display (bonus)

---

## File Structure
```
cse108final/
├── app.py                 # Main Flask app
├── setup.py              # Initialize database
├── requirements.txt      # Python packages
├── render.yaml          # Render deployment config
├── .env.example         # Environment template
├── .gitignore           # Git ignore rules
├── README.md            # Main documentation
├── SCHEMA.md            # Database schema info
├── DEVELOPMENT_GUIDE.md # Developer guide
├── QUICK_REF.md         # This file
├── templates/           # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── signup.html
│   ├── profile.html
│   ├── settings.html
│   ├── admin_dashboard.html
│   ├── admin_users.html
│   ├── admin_posts.html
│   ├── 404.html
│   └── 500.html
└── static/
    └── style.css        # CSS styling
```

---

## Model Relationships

```
User
├── has many Posts (cascade delete)
└── has many Comments (cascade delete)

Post
├── belongs to User (author)
└── has many Comments (cascade delete)

Comment
├── belongs to User (author)
└── belongs to Post
```

---

## Testing Checklist

Before deployment:
- [ ] Can create account with validation
- [ ] Can login/logout
- [ ] Can change password
- [ ] Can change username
- [ ] Admin can view all users
- [ ] Admin can delete users
- [ ] Admin can toggle admin status
- [ ] Admin can view all posts
- [ ] Admin can delete posts
- [ ] Feed displays posts (once implemented)
- [ ] Profile shows user's posts
- [ ] No SQL errors in console
- [ ] CSS loads correctly
- [ ] Mobile responsive

---

## Security Reminders

✅ Implemented:
- Password hashing with Werkzeug
- SQL injection protection with ORM
- Secure session handling
- Admin decorators for protected routes

⚠️ TODO for production:
- Change SECRET_KEY (Render auto-generates)
- Add CSRF protection (Flask-WTF)
- Enable HTTPS only
- Add rate limiting for login
- Add logging
- Hide sensitive errors
- Regular security updates

---

## Common Error Messages

| Error | Fix |
|-------|-----|
| `werkzeug.routing.exceptions.BuildError: Could not build url` | Function name in `url_for()` doesn't match route function name |
| `sqlalchemy.exc.IntegrityError: UNIQUE constraint failed` | Trying to create duplicate username/email |
| `jinja2.exceptions.TemplateNotFound` | Template filename is wrong or not in templates/ |
| `KeyError: user_id` | Trying to access `session['user_id']` without being logged in |

---

## Useful Python One-Liners

```bash
# Count total users
python -c "from app import *; app.app_context().push(); print(User.query.count())"

# Delete all data (careful!)
python -c "from app import *; app.app_context().push(); \
db.drop_all(); db.create_all(); print('Database reset')"

# Add test user
python -c "from app import *; app.app_context().push(); \
u = User(username='test', email='test@test.com'); \
u.set_password('test123'); db.session.add(u); db.session.commit(); \
print('Test user created')"
```

---

## Next Steps

1. All developers: Review this guide and DEVELOPMENT_GUIDE.md
2. Placeholder: Implement feed/sorting/filtering
3. Sharknado: Enhance profile page and add bonus features
4. All: Test locally before pushing to GitHub
5. All: Create PRs for code review
6. Deploy to Render when ready
