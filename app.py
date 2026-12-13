from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, Response, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
from threading import Lock
from urllib.parse import urlsplit
import re
import os
import click
from dotenv import load_dotenv
from sqlalchemy import text
from rapidfuzz import fuzz

app = Flask(__name__)
load_dotenv(os.path.join(app.root_path, '.env.local'), override=False)
database_url = os.environ.get('DATABASE_URL', 'sqlite:///forum.db')
if database_url.startswith('postgres://'):
    database_url = 'postgresql+psycopg://' + database_url[len('postgres://'):]
elif database_url.startswith('postgresql://'):
    database_url = 'postgresql+psycopg://' + database_url[len('postgresql://'):]
app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'pool_pre_ping': True}
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

if os.environ.get('RENDER') and (
    not os.environ.get('DATABASE_URL') or not os.environ.get('SECRET_KEY')
):
    raise RuntimeError('DATABASE_URL and SECRET_KEY must be configured on Render.')

db = SQLAlchemy(app)

# Profile picture settings
MAX_AVATAR_BYTES = 2 * 1024 * 1024  # 2 MB
AVATAR_SIGNATURES = {
    b'\x89PNG\r\n\x1a\n': 'image/png',
    b'\xff\xd8\xff': 'image/jpeg',
    b'GIF87a': 'image/gif',
    b'GIF89a': 'image/gif',
}


# ============================================================================
# DATABASE MODELS
# ============================================================================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    profile_picture_data = db.deferred(db.Column(db.LargeBinary))
    profile_picture_mimetype = db.Column(db.String(50))
    
    posts = db.relationship('Post', backref='author', lazy=True, cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='author', lazy=True, cascade='all, delete-orphan')
    
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    votes = db.relationship('PostVote', backref='post', lazy=True, cascade='all, delete-orphan',)
    
    comments = db.relationship('Comment', backref='post', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Post {self.title}>'


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    votes = db.relationship('CommentVote', backref='comment', lazy=True, cascade='all, delete-orphan')

    @property
    def score(self):
        return sum(vote.value for vote in self.votes)
    
    def __repr__(self):
        return f'<Comment by {self.author.username}>'
    
    
class CommentVote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    value = db.Column(db.Integer, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    comment_id = db.Column(db.Integer, db.ForeignKey('comment.id'), nullable=False)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'comment_id', name='unique_comment_vote'),
    )

    def __repr__(self):
        return f'<CommentVote {self.value}>'


class PostVote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    value = db.Column(db.Integer, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'post_id', name='unique_post_vote'),
    )

    def __repr__(self):
        return f'<PostVote {self.value}>'


_database_ready = False
_database_lock = Lock()


def migrate_profile_picture_columns(engine):
    with engine.begin() as connection:
        if engine.dialect.name == 'sqlite':
            connection.exec_driver_sql("BEGIN IMMEDIATE")
            columns = {
                row[1] for row in connection.exec_driver_sql('PRAGMA table_info("user")')
            }
            if 'profile_picture_data' not in columns:
                connection.exec_driver_sql('ALTER TABLE "user" ADD COLUMN profile_picture_data BLOB')
            if 'profile_picture_mimetype' not in columns:
                connection.exec_driver_sql('ALTER TABLE "user" ADD COLUMN profile_picture_mimetype VARCHAR(50)')
        elif engine.dialect.name == 'postgresql':
            connection.exec_driver_sql(
                'ALTER TABLE "user" ADD COLUMN IF NOT EXISTS profile_picture_data BYTEA'
            )
            connection.exec_driver_sql(
                'ALTER TABLE "user" ADD COLUMN IF NOT EXISTS profile_picture_mimetype VARCHAR(50)'
            )
        else:
            raise RuntimeError('Profile picture migration supports only SQLite and PostgreSQL.')


def ensure_database():
    global _database_ready
    if _database_ready:
        return
    with _database_lock:
        if not _database_ready:
            db.create_all()
            migrate_profile_picture_columns(db.engine)
            _database_ready = True


@app.before_request
def initialize_database():
    ensure_database()


_post_search_index_ready = False
_post_search_index_lock = Lock()


def ensure_post_search_index():
    global _post_search_index_ready

    if db.engine.dialect.name != 'sqlite':
        return
    if _post_search_index_ready:
        return

    with _post_search_index_lock:
        if _post_search_index_ready:
            return

        with db.engine.begin() as connection:
            search_table_exists = connection.execute(text(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'post_search'"
            )).first() is not None

            connection.exec_driver_sql(
                "CREATE VIRTUAL TABLE IF NOT EXISTS post_search "
                "USING fts5(title, content, content='post', content_rowid='id', "
                "tokenize='porter unicode61')"
            )
            connection.exec_driver_sql(
                "CREATE TRIGGER IF NOT EXISTS post_search_insert AFTER INSERT ON post BEGIN "
                "INSERT INTO post_search(rowid, title, content) "
                "VALUES (new.id, new.title, new.content); END"
            )
            connection.exec_driver_sql(
                "CREATE TRIGGER IF NOT EXISTS post_search_update AFTER UPDATE OF title, content ON post BEGIN "
                "INSERT INTO post_search(post_search, rowid, title, content) "
                "VALUES ('delete', old.id, old.title, old.content); "
                "INSERT INTO post_search(rowid, title, content) "
                "VALUES (new.id, new.title, new.content); END"
            )
            connection.exec_driver_sql(
                "CREATE TRIGGER IF NOT EXISTS post_search_delete AFTER DELETE ON post BEGIN "
                "INSERT INTO post_search(post_search, rowid, title, content) "
                "VALUES ('delete', old.id, old.title, old.content); END"
            )

            if not search_table_exists:
                connection.exec_driver_sql(
                    "INSERT INTO post_search(post_search) VALUES ('rebuild')"
                )

        _post_search_index_ready = True


@app.cli.command('promote-admin')
@click.argument('username')
def promote_admin(username):
    """Grant admin access to an existing account."""
    ensure_database()
    user = User.query.filter_by(username=username).first()
    if user is None:
        raise click.ClickException('User not found. Sign up before promoting the account.')
    user.is_admin = True
    db.session.commit()
    click.echo(f'Admin access granted to {user.username}.')


# ============================================================================
# AUTHENTICATION & DECORATORS
# ============================================================================

def get_safe_next(target):
    if target:
        parsed_target = urlsplit(target)
        if (
            not parsed_target.scheme
            and not parsed_target.netloc
            and parsed_target.path.startswith('/')
            and not parsed_target.path.startswith('//')
            and '\\' not in parsed_target.path
        ):
            return target
    return url_for('index')


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in first.', 'warning')
            target = request.path if request.method == 'GET' else request.referrer
            return redirect(url_for('login', next=get_safe_next(target)))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in first.', 'warning')
            return redirect(url_for('login'))
        
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin:
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))
        
        return f(*args, **kwargs)
    return decorated_function


# ============================================================================
# AUTHENTICATION ROUTES
# ============================================================================

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    next_url = get_safe_next(request.values.get('next'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validation
        if not all([username, email, password, confirm_password]):
            flash('All fields are required.', 'danger')
            return redirect(url_for('signup', next=next_url))
        
        if len(username) < 3:
            flash('Username must be at least 3 characters.', 'danger')
            return redirect(url_for('signup', next=next_url))
        
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return redirect(url_for('signup', next=next_url))
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('signup', next=next_url))
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return redirect(url_for('signup', next=next_url))
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return redirect(url_for('signup', next=next_url))
        
        # Create new user
        new_user = User(username=username, email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        session['user_id'] = new_user.id
        session['username'] = new_user.username
        session['is_admin'] = new_user.is_admin
        flash('Account created successfully!', 'success')
        return redirect(next_url)
    
    return render_template('signup.html', next_url=next_url)


@app.route('/login', methods=['GET', 'POST'])
def login():
    next_url = get_safe_next(request.values.get('next'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Username and password are required.', 'danger')
            return redirect(url_for('login', next=next_url))
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['is_admin'] = user.is_admin
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(next_url)
        else:
            flash('Invalid username or password.', 'danger')
            return redirect(url_for('login', next=next_url))
    
    return render_template('login.html', next_url=next_url)


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/posts/new', methods=['GET', 'POST'])
@login_required
def new_post():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()

        if not title or not content:
            flash('Title and content are required.', 'danger')
            return redirect(url_for('new_post'))

        post = Post(
            title=title,
            content=content,
            user_id=session['user_id'],
        )
        db.session.add(post)
        db.session.commit()

        flash('Post created!', 'success')
        return redirect(url_for('index'))

    return render_template('new_post.html')


def redirect_to_feed(anchor=None):
    search_query = request.form.get('q', '').strip()
    page = max(request.form.get('page', 1, type=int) or 1, 1)

    if search_query:
        destination = url_for('index', q=search_query, page=page)
    else:
        sort_mode = request.form.get('sort', 'popular')
        if sort_mode not in ('popular', 'newest'):
            sort_mode = 'popular'
        destination = url_for('index', sort=sort_mode, page=page)

    if anchor:
        destination += f'#{anchor}'
    return redirect(destination)


@app.route('/posts/<int:post_id>/vote/<value>', methods=['POST'])
@login_required
def vote_post(post_id, value):
    try:
        value = int(value)
    except (TypeError, ValueError):
        return redirect(url_for('index'))

    if value not in (1, -1):
        return redirect(url_for('index'))

    post = Post.query.get_or_404(post_id)
    vote = PostVote.query.filter_by(
        user_id=session['user_id'],
        post_id=post.id,
    ).first()

    if vote:
        if vote.value == value:
            db.session.delete(vote)
        else:
            vote.value = value
    else:
        db.session.add(PostVote(
            user_id=session['user_id'],
            post_id=post.id,
            value=value,
        ))

    db.session.commit()

    if request.headers.get('X-Requested-With') == 'fetch':
        score = sum(item.value for item in post.votes)
        active_vote = PostVote.query.filter_by(
            user_id=session['user_id'],
            post_id=post.id,
        ).first()
        return jsonify(score=score, active=active_vote.value if active_vote else 0)

    next_page = request.form.get('next')
    if next_page == 'view':
        return redirect(url_for('view_post', post_id=post.id) + f'#post-{post.id}')
    return redirect_to_feed(f'post-{post.id}')


@app.route('/posts/<int:post_id>/reply', methods=['POST'])
@login_required
def reply_to_post(post_id):
    post = Post.query.get_or_404(post_id)
    content = request.form.get('content', '').strip()

    if not content:
        flash('Reply cannot be empty.', 'danger')
    else:
        reply = Comment(
            content=content,
            user_id=session['user_id'],
            post_id=post.id,
        )
        db.session.add(reply)
        db.session.commit()
        flash('Reply posted!', 'success')

    next_page = request.form.get('next')
    if next_page == 'view':
        return redirect(url_for('view_post', post_id=post.id))
    return redirect_to_feed()


@app.route('/replies/<int:comment_id>/vote/<value>', methods=['POST'])
@login_required
def vote_comment(comment_id, value):
    try:
        value = int(value)
    except (TypeError, ValueError):
        return redirect(url_for('index'))

    if value not in (1, -1):
        return redirect(url_for('index'))

    reply = Comment.query.get_or_404(comment_id)
    vote = CommentVote.query.filter_by(
        user_id=session['user_id'],
        comment_id=reply.id,
    ).first()

    if vote:
        if vote.value == value:
            db.session.delete(vote)
        else:
            vote.value = value
    else:
        db.session.add(CommentVote(
            user_id=session['user_id'],
            comment_id=reply.id,
            value=value,
        ))

    db.session.commit()

    if request.headers.get('X-Requested-With') == 'fetch':
        score = sum(item.value for item in reply.votes)
        active_vote = CommentVote.query.filter_by(
            user_id=session['user_id'],
            comment_id=reply.id,
        ).first()
        return jsonify(score=score, active=active_vote.value if active_vote else 0)

    next_page = request.form.get('next')
    if next_page == 'view':
        return redirect(url_for('view_post', post_id=reply.post_id) + f'#reply-{reply.id}')
    return redirect_to_feed(f'reply-{reply.id}')


# ============================================================================
# PROFILE & SETTINGS ROUTES (Snail's part)
# ============================================================================

def get_avatar_mimetype(data):
    """Return the image mimetype if the bytes look like png/jpeg/gif/webp, else None."""
    for signature, mimetype in AVATAR_SIGNATURES.items():
        if data.startswith(signature):
            return mimetype
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'image/webp'
    return None


def get_profile_stats(user, posts):
    return {
        'post_count': len(posts),
        'comment_count': len(user.comments),
        'total_score': sum(vote.value for post in posts for vote in post.votes),
    }


@app.route('/profile', methods=['GET'])
@login_required
def profile():
    user = User.query.get(session['user_id'])
    posts = Post.query.filter_by(user_id=user.id).order_by(Post.created_at.desc()).all()
    return render_template(
        'profile.html',
        user=user,
        posts=posts,
        stats=get_profile_stats(user, posts),
        is_own_profile=True,
    )


@app.route('/users/<string:username>')
@login_required
def user_profile(username):
    user = User.query.filter_by(username=username).first_or_404()
    posts = Post.query.filter_by(user_id=user.id).order_by(Post.created_at.desc()).all()
    is_own_profile = session.get('user_id') == user.id
    return render_template(
        'profile.html',
        user=user,
        posts=posts,
        stats=get_profile_stats(user, posts),
        is_own_profile=is_own_profile,
    )


@app.route('/avatar/<int:user_id>')
def avatar(user_id):
    user = User.query.get_or_404(user_id)
    if not user.profile_picture_mimetype or not user.profile_picture_data:
        abort(404)
    response = Response(user.profile_picture_data, mimetype=user.profile_picture_mimetype)
    response.headers['Cache-Control'] = 'private, max-age=3600'
    return response


@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'change_password':
            old_password = request.form.get('old_password', '')
            new_password = request.form.get('new_password', '')
            confirm_password = request.form.get('confirm_password', '')
            
            if not user.check_password(old_password):
                flash('Current password is incorrect.', 'danger')
                return redirect(url_for('settings'))
            
            if len(new_password) < 6:
                flash('New password must be at least 6 characters.', 'danger')
                return redirect(url_for('settings'))
            
            if new_password != confirm_password:
                flash('New passwords do not match.', 'danger')
                return redirect(url_for('settings'))
            
            user.set_password(new_password)
            db.session.commit()
            flash('Password changed successfully!', 'success')
            return redirect(url_for('settings'))
        
        elif action == 'update_username':
            new_username = request.form.get('new_username', '').strip()
            
            if len(new_username) < 3:
                flash('Username must be at least 3 characters.', 'danger')
                return redirect(url_for('settings'))
            
            if new_username != user.username and User.query.filter_by(username=new_username).first():
                flash('Username already taken.', 'danger')
                return redirect(url_for('settings'))
            
            user.username = new_username
            session['username'] = new_username
            db.session.commit()
            flash('Username updated successfully!', 'success')
            return redirect(url_for('settings'))
        
        elif action == 'update_picture':
            file = request.files.get('profile_picture')
            
            if not file or file.filename == '':
                flash('Please choose an image first.', 'danger')
                return redirect(url_for('settings'))
            
            data = file.read(MAX_AVATAR_BYTES + 1)
            if len(data) > MAX_AVATAR_BYTES:
                flash('Image must be 2 MB or smaller.', 'danger')
                return redirect(url_for('settings'))
            
            mimetype = get_avatar_mimetype(data)
            if not mimetype:
                flash('Invalid image. Use a PNG, JPG, GIF, or WEBP file.', 'danger')
                return redirect(url_for('settings'))
            
            user.profile_picture_data = data
            user.profile_picture_mimetype = mimetype
            user.updated_at = datetime.utcnow()
            db.session.commit()
            flash('Profile picture updated!', 'success')
            return redirect(url_for('settings'))
        
        elif action == 'remove_picture':
            user.profile_picture_data = None
            user.profile_picture_mimetype = None
            user.updated_at = datetime.utcnow()
            db.session.commit()
            flash('Profile picture removed.', 'info')
            return redirect(url_for('settings'))
    
    return render_template('settings.html', user=user)


# ============================================================================
# ADMIN ROUTES
# ============================================================================

@app.route('/admin', methods=['GET'])
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    total_posts = Post.query.count()
    total_comments = Comment.query.count()
    
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()
    recent_posts = Post.query.order_by(Post.created_at.desc()).limit(10).all()
    
    return render_template('admin_dashboard.html', 
                         total_users=total_users,
                         total_posts=total_posts,
                         total_comments=total_comments,
                         recent_users=recent_users,
                         recent_posts=recent_posts)


@app.route('/admin/users', methods=['GET'])
@admin_required
def admin_users():
    page = request.args.get('page', 1, type=int)
    users = User.query.paginate(page=page, per_page=20)
    return render_template('admin_users.html', users=users)


@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def admin_delete_user(user_id):
    if user_id == session['user_id']:
        flash('You cannot delete your own account.', 'danger')
        return redirect(url_for('admin_users'))
    
    user = User.query.get(user_id)
    if not user:
        flash('User not found.', 'danger')
        return redirect(url_for('admin_users'))
    
    username = user.username
    db.session.delete(user)
    db.session.commit()
    flash(f'User "{username}" has been deleted.', 'success')
    return redirect(url_for('admin_users'))


@app.route('/admin/users/<int:user_id>/toggle-admin', methods=['POST'])
@admin_required
def admin_toggle_admin(user_id):
    if user_id == session['user_id']:
        flash('You cannot change your own admin status.', 'danger')
        return redirect(url_for('admin_users'))
    
    user = User.query.get(user_id)
    if not user:
        flash('User not found.', 'danger')
        return redirect(url_for('admin_users'))
    
    user.is_admin = not user.is_admin
    db.session.commit()
    status = 'promoted to admin' if user.is_admin else 'removed from admin'
    flash(f'User "{user.username}" has been {status}.', 'success')
    return redirect(url_for('admin_users'))


@app.route('/admin/posts', methods=['GET'])
@admin_required
def admin_posts():
    page = request.args.get('page', 1, type=int)
    posts = Post.query.order_by(Post.created_at.desc()).paginate(page=page, per_page=20)
    return render_template('admin_posts.html', posts=posts)


@app.route('/admin/posts/<int:post_id>/delete', methods=['POST'])
@admin_required
def admin_delete_post(post_id):
    post = Post.query.get(post_id)
    if not post:
        flash('Post not found.', 'danger')
        return redirect(url_for('admin_posts'))
    
    post_title = post.title
    db.session.delete(post)
    db.session.commit()
    flash(f'Post "{post_title}" has been deleted.', 'success')
    return redirect(url_for('admin_posts'))


# ============================================================================
# PUBLIC ROUTES (placeholder for feed - to be implemented by Placeholder dev)
# ============================================================================

@app.route('/', methods=['GET'])
def index():
    ensure_post_search_index()
    search_query = request.args.get('q', '').strip()[:200]
    per_page = 25
    page = max(request.args.get('page', 1, type=int), 1)

    if search_query:
        search_terms = list(dict.fromkeys(re.findall(r"[^\W_]+", search_query, re.UNICODE)))
        if search_terms:
            if db.engine.dialect.name == 'sqlite':
                match_query = ' OR '.join(f'"{term}"' for term in search_terms)
                search_sql = text(
                    "SELECT rowid FROM post_search "
                    "WHERE post_search MATCH :query "
                    "ORDER BY bm25(post_search, 5.0, 1.0), rowid DESC"
                )
            elif db.engine.dialect.name == 'postgresql':
                match_query = ' | '.join(search_terms)
                search_sql = text(
                    "SELECT id FROM post, "
                    "to_tsquery('english', :query) AS search_query "
                    "WHERE (setweight(to_tsvector('english', title), 'A') || "
                    "setweight(to_tsvector('english', content), 'D')) @@ search_query "
                    "ORDER BY ts_rank_cd("
                    "setweight(to_tsvector('english', title), 'A') || "
                    "setweight(to_tsvector('english', content), 'D'), "
                    "search_query) DESC, id DESC"
                )
            else:
                raise RuntimeError('Search supports only SQLite and PostgreSQL.')
            matching_ids = db.session.execute(
                search_sql, {'query': match_query}
            ).scalars().all()
            all_posts = Post.query.all()
            posts_by_id = {post.id: post for post in all_posts}
            exact_post_ids = set(matching_ids)
            posts = [posts_by_id[post_id] for post_id in matching_ids if post_id in posts_by_id]

            if any(len(term) >= 3 for term in search_terms):
                fuzzy_matches = []
                for post in all_posts:
                    if post.id in exact_post_ids:
                        continue
                    title_score = fuzz.WRatio(search_query, post.title) * 1.15
                    content_score = fuzz.WRatio(search_query, post.content)
                    relevance_score = max(title_score, content_score)
                    if relevance_score >= 60:
                        fuzzy_matches.append((relevance_score, post))

                fuzzy_matches.sort(
                    key=lambda match: (-match[0], -match[1].created_at.timestamp())
                )
                posts.extend(post for _, post in fuzzy_matches)
        else:
            posts = []
        sort_mode = 'relevance'
        total_count = len(posts)
        total_pages = max(1, (total_count + per_page - 1) // per_page)
        page = min(page, total_pages)
        start = (page - 1) * per_page
        posts = posts[start:start + per_page]
    else:
        sort_mode = request.args.get('sort', 'popular')
        if sort_mode == 'newest':
            posts_query = Post.query.order_by(Post.created_at.desc())
        else:
            sort_mode = 'popular'
            post_score = db.func.coalesce(db.func.sum(PostVote.value), 0)
            posts_query = Post.query.outerjoin(PostVote).group_by(Post.id).order_by(
                post_score.desc(),
                Post.created_at.desc(),
            )

        total_count = posts_query.count()
        total_pages = max(1, (total_count + per_page - 1) // per_page)
        page = min(page, total_pages)
        posts = posts_query.paginate(page=page, per_page=per_page, error_out=False).items

    for post in posts:
        post.sorted_comments = sorted(post.comments, key=lambda reply: (-reply.score, reply.created_at))
    return render_template(
        'index.html',
        posts=posts,
        sort_mode=sort_mode,
        search_query=search_query,
        page=page,
        total_pages=total_pages,
        has_prev=page > 1,
        has_next=page < total_pages,
    )

@app.route('/posts/<int:post_id>')
def view_post(post_id):
    post = Post.query.get_or_404(post_id)
    score = db.session.query(
        db.func.coalesce(db.func.sum(PostVote.value), 0)
    ).filter_by(post_id=post.id).scalar()
    sorted_comments = sorted(post.comments, key=lambda reply: (-reply.score, reply.created_at))

    return render_template('view_post.html', post=post, score=score, sorted_comments=sorted_comments)


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404


@app.errorhandler(500)
def server_error(e):
    db.session.rollback()
    return render_template('500.html'), 500


# ============================================================================
# DATABASE INITIALIZATION
# ============================================================================

def init_db():
    with app.app_context():
        ensure_database()
        
        # Create default admin user if none exists
        if db.engine.dialect.name == 'sqlite' and User.query.count() == 0:
            admin = User(username='admin', email='admin@forum.local', is_admin=True)
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            print("Database initialized. Default admin user created:")
            print("  Username: admin")
            print("  Password: admin123")
            print("  CHANGE THIS PASSWORD IMMEDIATELY after first login!")


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
