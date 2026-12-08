"""
Schema and Migration Guide for Forum Development

This file documents the database structure and how to extend it
for different components of the forum application.
"""

# ============================================================================
# CURRENT SCHEMA (Snail's Implementation)
# ============================================================================

# User Table
# - id (Integer, Primary Key)
# - username (String 80, Unique, NOT NULL)
# - email (String 120, Unique, NOT NULL)
# - password_hash (String 255, NOT NULL)
# - is_admin (Boolean, default=False)
# - created_at (DateTime, default=UTC now)
# - updated_at (DateTime, auto-update on change)
# - Relationships: posts, comments (cascade delete)

# Post Table
# - id (Integer, Primary Key)
# - title (String 200, NOT NULL)
# - content (Text, NOT NULL)
# - user_id (Integer, Foreign Key -> User.id)
# - created_at (DateTime, default=UTC now, indexed)
# - updated_at (DateTime, auto-update on change)
# - Relationships: comments (cascade delete)

# Comment Table
# - id (Integer, Primary Key)
# - content (Text, NOT NULL)
# - user_id (Integer, Foreign Key -> User.id)
# - post_id (Integer, Foreign Key -> Post.id)
# - created_at (DateTime, default=UTC now, indexed)
# - updated_at (DateTime, auto-update on change)

# ============================================================================
# FOR FEED DEVELOPMENT (Placeholder)
# ============================================================================

# Optional: Add to Post table for better sorting/filtering
# - like_count (Integer, default=0) - for popularity sorting
# - is_pinned (Boolean, default=False) - for admin pinning posts
# - tags (String, optional) - comma-separated for filtering

# Example migration (not needed for current implementation):
# ALTER TABLE post ADD COLUMN like_count INTEGER DEFAULT 0;

# ============================================================================
# FOR PROFILE DEVELOPMENT (Sharknado)
# ============================================================================

# Optional: Add to User table
# - bio (Text, nullable) - User biography
# - profile_picture_url (String, nullable) - URL to profile picture
# - profile_picture_data (LargeBinary, nullable) - Binary image data

# To add these fields, modify User model:
#     bio = db.Column(db.Text)
#     profile_picture_url = db.Column(db.String(255))
# 
# Then re-run:
#     db.create_all()  # Flask will auto-create new columns

# ============================================================================
# HELPER QUERIES FOR DEVELOPMENT
# ============================================================================

# In Python shell with 'python app.py' context:

# Create test data:
# 
# user = User(username='testuser', email='test@example.com')
# user.set_password('password123')
# db.session.add(user)
# db.session.commit()
#
# post = Post(title='My First Post', content='Hello world!', user_id=user.id)
# db.session.add(post)
# db.session.commit()
#
# comment = Comment(content='Great post!', user_id=user.id, post_id=post.id)
# db.session.add(comment)
# db.session.commit()

# Get all posts ordered by date:
# posts = Post.query.order_by(Post.created_at.desc()).all()

# Get posts by specific user:
# user_posts = Post.query.filter_by(user_id=user_id).all()

# Get posts with their authors:
# posts = Post.query.join(User).all()
# for post in posts:
#     print(f"{post.title} by {post.author.username}")

# Count comments per post:
# post = Post.query.get(1)
# print(f"Comments: {len(post.comments)}")

# Search posts:
# results = Post.query.filter(Post.title.ilike(f'%{query}%')).all()

# Delete a post and its comments:
# post = Post.query.get(1)
# db.session.delete(post)  # Cascade delete handles comments
# db.session.commit()

# ============================================================================
# PERFORMANCE CONSIDERATIONS
# ============================================================================

# Indexes are set up for:
# - User.username, User.email (for quick login lookups)
# - Post.user_id, Post.created_at (for user's posts and feed sorting)
# - Comment.user_id, Comment.post_id, Comment.created_at

# For large datasets (thousands of posts), consider adding:
# - Full-text search indexes
# - Pagination (already implemented in admin routes)
# - Query caching

# ============================================================================
# BACKUP & RECOVERY
# ============================================================================

# To backup the database:
# cp forum.db forum.db.backup

# To reset the database:
# rm forum.db
# python app.py  # Recreates with default admin user

# To export data:
# import json
# posts = Post.query.all()
# data = [{
#     'id': p.id,
#     'title': p.title,
#     'author': p.author.username,
#     'created': p.created_at.isoformat()
# } for p in posts]
# json.dump(data, open('posts.json', 'w'))
