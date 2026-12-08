# Development Guide - Text Forum Application

## Quick Start for Developers

### Installation (First Time Only)

```bash
# 1. Clone the repository
git clone <repository-url>
cd cse108final

# 2. Create virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Initialize database with default admin
python setup.py

# 5. Run the application
python app.py
```

The app will start at `http://localhost:5000`

### Default Admin Credentials
- **Username:** `admin`
- **Password:** `admin123`
- ⚠️ **Change immediately after first login!**

---

## For Placeholder (Feed Developer)

### Your Task
Build the main forum feed with filtering, sorting, and search capabilities.

### Current State
- Route `/` exists but only shows welcome message
- Database has `Post` and `Comment` models ready
- Bootstrap UI framework is set up

### Quick Integration Example

**Step 1: Add a route in `app.py`**

```python
@app.route('/feed', methods=['GET'])
def feed():
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    sort = request.args.get('sort', 'recent')  # recent, popular, etc.
    search = request.args.get('search', '')
    author = request.args.get('author', '')
    
    # Build query
    query = Post.query
    
    # Apply filters
    if search:
        query = query.filter(Post.title.ilike(f'%{search}%') | 
                           Post.content.ilike(f'%{search}%'))
    
    if author:
        query = query.join(User).filter(User.username.ilike(f'%{author}%'))
    
    # Apply sorting
    if sort == 'popular':
        query = query.outerjoin(Comment).group_by(Post.id)\
            .order_by(func.count(Comment.id).desc())
    else:  # default: recent
        query = query.order_by(Post.created_at.desc())
    
    # Paginate
    posts = query.paginate(page=page, per_page=20)
    
    return render_template('feed.html', posts=posts, sort=sort, search=search)
```

**Step 2: Create `templates/feed.html`**

```html
{% extends "base.html" %}

{% block title %}Forum Feed{% endblock %}

{% block content %}
<div class="row">
    <div class="col-md-9">
        <!-- Search & Filter Bar -->
        <div class="card mb-4">
            <div class="card-body">
                <form method="GET" class="row g-2">
                    <div class="col-md-4">
                        <input type="text" name="search" class="form-control" 
                               placeholder="Search posts..." value="{{ search }}">
                    </div>
                    <div class="col-md-3">
                        <select name="sort" class="form-select">
                            <option value="recent" {% if sort == 'recent' %}selected{% endif %}>Newest</option>
                            <option value="popular" {% if sort == 'popular' %}selected{% endif %}>Most Discussed</option>
                        </select>
                    </div>
                    <div class="col-md-3">
                        <input type="text" name="author" class="form-control" 
                               placeholder="By author..." value="{{ author }}">
                    </div>
                    <div class="col-md-2">
                        <button type="submit" class="btn btn-primary w-100">Filter</button>
                    </div>
                </form>
            </div>
        </div>
        
        <!-- Posts -->
        {% for post in posts.items %}
            <div class="card mb-3">
                <div class="card-body">
                    <h5 class="card-title">{{ post.title }}</h5>
                    <p class="card-text">{{ post.content[:200] }}...</p>
                    <footer class="blockquote-footer">
                        by <a href="#">{{ post.author.username }}</a> 
                        on {{ post.created_at.strftime('%b %d, %Y') }}
                        | {{ post.comments|length }} comments
                    </footer>
                </div>
            </div>
        {% endfor %}
        
        <!-- Pagination -->
        {% if posts.pages > 1 %}
            <nav>
                <ul class="pagination">
                    <!-- Add pagination links here -->
                </ul>
            </nav>
        {% endif %}
    </div>
    
    <div class="col-md-3">
        <!-- Sidebar: Stats, trending, etc. -->
    </div>
</div>
{% endblock %}
```

### Useful SQLAlchemy Patterns

```python
from sqlalchemy import func

# Count posts by user
post_counts = db.session.query(User.username, func.count(Post.id))\
    .outerjoin(Post).group_by(User.username).all()

# Find most active users
active_users = db.session.query(User)\
    .outerjoin(Post).group_by(User.id)\
    .order_by(func.count(Post.id).desc()).limit(10).all()

# Get trending topics (most commented posts)
trending = db.session.query(Post)\
    .outerjoin(Comment).group_by(Post.id)\
    .order_by(func.count(Comment.id).desc()).limit(5).all()

# Full-text search (simulate)
search_term = 'python'
results = Post.query.filter(
    (Post.title.ilike(f'%{search_term}%')) | 
    (Post.content.ilike(f'%{search_term}%'))
).all()

# Date range filter
from datetime import datetime, timedelta
week_ago = datetime.utcnow() - timedelta(days=7)
recent = Post.query.filter(Post.created_at > week_ago).all()
```

---

## For Sharknado (Profile Developer)

### Your Task
Complete the user profile page and profile settings.

### Current State
- Route `GET /profile` exists and displays user's posts
- Route `POST /settings` handles both password and username changes
- Templates `profile.html` and `settings.html` exist but need enhancement

### What to Enhance

**Profile Page (`profile.html`)**
- Improve visual design
- Add stats (member since, post count, comment count)
- Add button to edit profile
- Add optional sections: bio, interests, etc.

**Example Enhancement:**

```html
<!-- Add to profile.html -->
<div class="card mb-4">
    <div class="card-header">
        <div class="row">
            <div class="col-md-9">
                <h3>{{ user.username }}</h3>
            </div>
            <div class="col-md-3 text-end">
                <a href="{{ url_for('settings') }}" class="btn btn-sm btn-primary">Edit Profile</a>
            </div>
        </div>
    </div>
    <div class="card-body">
        <div class="row">
            <div class="col-md-3">
                <!-- Profile picture area -->
                <div class="profile-picture" style="width: 150px; height: 150px; 
                     background-color: #ccc; border-radius: 50%; 
                     display: flex; align-items: center; justify-content: center;">
                    {{ user.username[0].upper() }}
                </div>
            </div>
            <div class="col-md-9">
                <p><strong>Email:</strong> {{ user.email }}</p>
                <p><strong>Member Since:</strong> {{ user.created_at.strftime('%B %d, %Y') }}</p>
                <p><strong>Posts:</strong> {{ posts|length }}</p>
                <p><strong>Comments:</strong> {{ user.comments|length }}</p>
            </div>
        </div>
    </div>
</div>
```

**Add Profile Picture Support (Bonus)**

If you want to add profile pictures, modify the `User` model in `app.py`:

```python
class User(db.Model):
    # ... existing fields ...
    
    # Add these fields:
    profile_picture_url = db.Column(db.String(255))  # URL to external image
    bio = db.Column(db.Text)  # User biography
```

Then create a file upload endpoint:

```python
from werkzeug.utils import secure_filename
import os

UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

@app.route('/profile/upload-picture', methods=['POST'])
@login_required
def upload_profile_picture():
    if 'profile_picture' not in request.files:
        flash('No file selected', 'danger')
        return redirect(url_for('profile'))
    
    file = request.files['profile_picture']
    
    if file.filename == '':
        flash('No file selected', 'danger')
        return redirect(url_for('profile'))
    
    if file and allowed_file(file.filename):
        filename = secure_filename(f"profile_{session['user_id']}_{file.filename}")
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        user = User.query.get(session['user_id'])
        user.profile_picture_url = f"/static/uploads/{filename}"
        db.session.commit()
        
        flash('Profile picture updated!', 'success')
        return redirect(url_for('profile'))
    
    flash('Invalid file type. Use: png, jpg, jpeg, gif', 'danger')
    return redirect(url_for('profile'))

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
```

---

## Snail's Implementation (Already Complete)

✅ **Completed Features:**
- User authentication (signup/login/logout)
- Password security with hashing
- Admin dashboard with statistics
- User management (create, delete, change admin status)
- Post moderation (view, delete)
- Settings page (password change, username change)
- Proper database schema with relationships

**Files Modified:**
- `app.py` - Main application logic
- `templates/` - All auth and admin templates
- `static/style.css` - Styling

---

## Common Development Tasks

### Add a New Model

```python
# In app.py, add:
class MyModel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Then run:
db.create_all()
```

### Create a New Page

```python
# 1. Add route in app.py
@app.route('/my-page')
def my_page():
    return render_template('my_page.html')

# 2. Create templates/my_page.html
{% extends "base.html" %}
{% block content %}
    <h1>My Page</h1>
{% endblock %}

# 3. Add navigation link in templates/base.html
<a class="nav-link" href="{{ url_for('my_page') }}">My Page</a>
```

### Query Data

```python
# Single item
user = User.query.get(1)
user = User.query.filter_by(username='admin').first()
user = User.query.filter(User.email.ilike('%gmail%')).first()

# Multiple items
all_users = User.query.all()
active_users = User.query.filter(User.created_at > some_date).all()

# Count
total = User.query.count()
admin_count = User.query.filter_by(is_admin=True).count()

# Paginate
page = User.query.paginate(page=1, per_page=20)
for user in page.items:
    print(user.username)

# Join
posts_with_authors = Post.query.join(User).filter(User.is_admin == True).all()

# Order
recent = Post.query.order_by(Post.created_at.desc()).all()
```

### Add Flash Messages

```python
# Success
flash('Operation successful!', 'success')

# Error
flash('Something went wrong!', 'danger')

# Warning
flash('Be careful!', 'warning')

# Info
flash('Here is some info.', 'info')
```

### Test Routes

Use this simple script to test endpoints:

```python
# test_app.py
from app import app

with app.test_client() as client:
    # Test public route
    response = client.get('/')
    assert response.status_code == 200
    
    # Test signup
    response = client.post('/signup', data={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123',
        'confirm_password': 'password123'
    }, follow_redirects=True)
    
    # Test login
    response = client.post('/login', data={
        'username': 'admin',
        'password': 'admin123'
    }, follow_redirects=True)
    assert b'Welcome back' in response.data
```

---

## Debugging Tips

### Enable Debug Mode
Add to `app.py` before `app.run()`:
```python
app.config['DEBUG'] = True
app.config['PROPAGATE_EXCEPTIONS'] = True
```

### Print Database Queries
```python
import logging
logging.basicConfig()
logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)
```

### Check Session Data
```python
@app.route('/debug/session')
def debug_session():
    return jsonify(dict(session))
```

### Database Inspection
```python
# In Python shell
from app import app, db, User

with app.app_context():
    users = User.query.all()
    for u in users:
        print(f"{u.id}: {u.username} (admin={u.is_admin})")
```

---

## Git Workflow

```bash
# Update your code
git add .
git commit -m "Add feed sorting functionality"

# Push to your branch
git push origin feature/your-feature

# Create Pull Request on GitHub for review
```

### Good Commit Messages
- ✅ `Add post filtering by date range`
- ✅ `Fix comment count display on feed`
- ✅ `Refactor feed sorting logic`
- ❌ `fix stuff`
- ❌ `update`

---

## Deployment Checklist

Before deploying to Render:

- [ ] Change `SECRET_KEY` to a secure random string
- [ ] Set `FLASK_ENV=production`
- [ ] Test all features locally
- [ ] Remove debug print statements
- [ ] Update dependencies: `pip freeze > requirements.txt`
- [ ] Test on staging environment
- [ ] Database migrations complete

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "Module not found" | Run `pip install -r requirements.txt` |
| Database locked | Delete `.db` and re-run `python setup.py` |
| Login not working | Check password with `python -c "from app import *; u=User.query.get(1); print(u.check_password('admin123'))"` |
| Template not found | Verify template name in `render_template()` and file exists in `templates/` |
| Changes not showing | Restart Flask server: `Ctrl+C` then `python app.py` |
| CSS not loading | Check `static/style.css` exists and clear browser cache |

---

## Resources

- **Flask Docs:** https://flask.palletsprojects.com/
- **SQLAlchemy Docs:** https://docs.sqlalchemy.org/
- **Bootstrap 5:** https://getbootstrap.com/docs/5.0/
- **Jinja2 Templates:** https://jinja.palletsprojects.com/
- **Werkzeug Security:** https://werkzeug.palletsprojects.com/security/

---

Happy coding! 🎉
