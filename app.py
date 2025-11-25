from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import os
import secrets
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

db = SQLAlchemy(app)

# Models
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    account_type = db.Column(db.String(50), nullable=False, default='Skills Seeker')
    name = db.Column(db.String(100))
    surname = db.Column(db.String(100))
    location = db.Column(db.String(100))
    city = db.Column(db.String(100))
    gender = db.Column(db.String(20))
    age = db.Column(db.Integer)
    qualifications = db.Column(db.Text)
    skills = db.Column(db.Text)
    employment_status = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    reset_token = db.Column(db.String(100))
    reset_token_expiry = db.Column(db.DateTime)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def generate_reset_token(self):
        self.reset_token = secrets.token_urlsafe(32)
        self.reset_token_expiry = datetime.utcnow() + timedelta(hours=1)
        return self.reset_token

class SkillsProgram(db.Model):
    __tablename__ = 'skills_programs'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    requirements = db.Column(db.Text)
    duration = db.Column(db.String(100))
    start_date = db.Column(db.DateTime)
    end_date = db.Column(db.DateTime)
    available_slots = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    category = db.Column(db.String(100))
    location = db.Column(db.String(100))

class ProgramApplication(db.Model):
    __tablename__ = 'program_applications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    program_id = db.Column(db.Integer, db.ForeignKey('skills_programs.id'), nullable=False)
    application_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='Pending')
    motivation_letter = db.Column(db.Text)
    resume_filename = db.Column(db.String(255))
    qualifications_filename = db.Column(db.String(255))
    id_document_filename = db.Column(db.String(255))
    additional_documents = db.Column(db.Text)  # JSON string for multiple files
    
    user = db.relationship('User', backref='applications')
    program = db.relationship('SkillsProgram', backref='applications')

class News(db.Model):
    __tablename__ = 'news'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    publish_date = db.Column(db.DateTime, default=datetime.utcnow)
    is_published = db.Column(db.Boolean, default=True)
    category = db.Column(db.String(100))
    image_url = db.Column(db.String(255))

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# Create tables
with app.app_context():
    db.create_all()

# Routes
@app.route('/')
def home():
    recent_news = News.query.filter_by(is_published=True).order_by(News.publish_date.desc()).limit(3).all()
    featured_programs = SkillsProgram.query.filter_by(is_active=True).order_by(SkillsProgram.created_at.desc()).limit(3).all()
    return render_template('index.html', recent_news=recent_news, featured_programs=featured_programs)

@app.route('/skills-news')
def skills_news():
    news_items = News.query.filter_by(is_published=True).order_by(News.publish_date.desc()).all()
    return render_template('skills_news.html', news_items=news_items)

@app.route('/skills-programs')
def skills_programs():
    programs = SkillsProgram.query.filter_by(is_active=True).order_by(SkillsProgram.created_at.desc()).all()
    return render_template('skills_programs.html', programs=programs)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        account_type = request.form.get('account_type')
        agree_terms = request.form.get('agree_terms')
        
        # Basic validation
        if not email or not password:
            flash('Email and password are required.', 'error')
            return render_template('register.html')
        
        if not agree_terms:
            flash('You must agree to the Terms and Conditions.', 'error')
            return render_template('register.html')
        
        if len(password) < 8:
            flash('Password must be at least 8 characters long.', 'error')
            return render_template('register.html')
        
        # Security: Prevent users from registering as Admin
        if account_type == 'Admin':
            flash('Admin accounts cannot be created through public registration.', 'error')
            return render_template('register.html')
        
        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered. Please use a different email or login.', 'error')
            return render_template('register.html')
        
        try:
            # Create new user
            new_user = User(
                email=email,
                account_type=account_type or 'Skills Seeker'  # Default to Skills Seeker
            )
            new_user.set_password(password)
            
            db.session.add(new_user)
            db.session.commit()
            
            flash('Registration successful! Please login with your credentials.', 'success')
            return redirect(url_for('login'))
            
        except Exception as e:
            db.session.rollback()
            flash('An error occurred during registration. Please try again.', 'error')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            user.last_login = datetime.utcnow()
            db.session.commit()
            login_user(user)
            flash('Login successful!', 'success')
            
            if user.account_type == 'Admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password', 'error')
    
    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    # Get user's applications
    user_applications = ProgramApplication.query.filter_by(user_id=current_user.id).order_by(ProgramApplication.application_date.desc()).all()
    return render_template('dashboard.html', applications=user_applications)

@app.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        # Validate current password
        if not current_user.check_password(current_password):
            flash('Current password is incorrect.', 'error')
            return render_template('change_password.html')
        
        # Validate new password
        if new_password != confirm_password:
            flash('New passwords do not match.', 'error')
            return render_template('change_password.html')
        
        if len(new_password) < 8:
            flash('New password must be at least 8 characters long.', 'error')
            return render_template('change_password.html')
        
        # Update password
        try:
            current_user.set_password(new_password)
            db.session.commit()
            flash('Password changed successfully!', 'success')
            return redirect(url_for('dashboard'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while changing your password. Please try again.', 'error')
    
    return render_template('change_password.html')

@app.route('/change-email', methods=['GET', 'POST'])
@login_required
def change_email():
    if request.method == 'POST':
        new_email = request.form.get('new_email')
        password = request.form.get('password')
        
        # Validate password
        if not current_user.check_password(password):
            flash('Password is incorrect.', 'error')
            return render_template('change_email.html')
        
        # Check if email is already taken
        existing_user = User.query.filter_by(email=new_email).first()
        if existing_user and existing_user.id != current_user.id:
            flash('This email is already registered to another account.', 'error')
            return render_template('change_email.html')
        
        # Update email
        try:
            current_user.email = new_email
            db.session.commit()
            flash('Email address updated successfully!', 'success')
            return redirect(url_for('dashboard'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while updating your email. Please try again.', 'error')
    
    return render_template('change_email.html')

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.account_type != 'Admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    total_users = User.query.count()
    total_applications = ProgramApplication.query.count()
    pending_applications = ProgramApplication.query.filter_by(status='Pending').count()
    skills_programs_count = SkillsProgram.query.count()
    active_news = News.query.filter_by(is_published=True).count()
    
    # Demographic data for charts
    users_by_city = db.session.query(User.city, db.func.count(User.id)).group_by(User.city).all()
    users_by_gender = db.session.query(User.gender, db.func.count(User.id)).group_by(User.gender).all()
    users_by_age = db.session.query(
        db.case(
            [
                (User.age < 25, 'Under 25'),
                (User.age.between(25, 35), '25-35'),
                (User.age.between(36, 45), '36-45'),
                (User.age > 45, 'Over 45')
            ],
            else_='Not specified'
        ),
        db.func.count(User.id)
    ).group_by('age_group').all()
    
    return render_template('admin_dashboard.html', 
                         total_users=total_users,
                         total_applications=total_applications,
                         pending_applications=pending_applications,
                         skills_programs_count=skills_programs_count,
                         active_news=active_news,
                         users_by_city=dict(users_by_city),
                         users_by_gender=dict(users_by_gender),
                         users_by_age=dict(users_by_age),
                         now=datetime.utcnow())

# Admin Reports Route
@app.route('/admin/reports')
@login_required
def admin_reports():
    if current_user.account_type != 'Admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    # Get all users for the table
    users = User.query.order_by(User.created_at.desc()).all()
    
    return render_template('admin_reports.html', users=users)

# API endpoint for user statistics
@app.route('/admin/api/user-stats')
@login_required
def admin_user_stats():
    if current_user.account_type != 'Admin':
        return jsonify({'error': 'Access denied'}), 403
    
    # Calculate statistics
    total_users = User.query.count()
    
    # Users by city
    users_by_city = db.session.query(User.city, db.func.count(User.id)).group_by(User.city).all()
    
    # Users by gender
    users_by_gender = db.session.query(User.gender, db.func.count(User.id)).group_by(User.gender).all()
    
    # Users by employment status
    users_by_employment = db.session.query(
        User.employment_status, 
        db.func.count(User.id)
    ).group_by(User.employment_status).all()
    
    return jsonify({
        'total_users': total_users,
        'users_by_city': dict(users_by_city),
        'users_by_gender': dict(users_by_gender),
        'users_by_employment': dict(users_by_employment)
    })

# New Admin Features
@app.route('/admin/programs')
@login_required
def admin_programs():
    if current_user.account_type != 'Admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    programs = SkillsProgram.query.order_by(SkillsProgram.created_at.desc()).all()
    return render_template('admin_programs.html', programs=programs)

@app.route('/admin/programs/create', methods=['GET', 'POST'])
@login_required
def create_program():
    if current_user.account_type != 'Admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        requirements = request.form.get('requirements')
        duration = request.form.get('duration')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')
        available_slots = request.form.get('available_slots')
        category = request.form.get('category')
        location = request.form.get('location')
        
        try:
            new_program = SkillsProgram(
                title=title,
                description=description,
                requirements=requirements,
                duration=duration,
                start_date=datetime.strptime(start_date, '%Y-%m-%d') if start_date else None,
                end_date=datetime.strptime(end_date, '%Y-%m-%d') if end_date else None,
                available_slots=int(available_slots) if available_slots else 0,
                category=category,
                location=location
            )
            db.session.add(new_program)
            db.session.commit()
            flash('Skills program created successfully!', 'success')
            return redirect(url_for('admin_programs'))
        except Exception as e:
            db.session.rollback()
            flash('Error creating program. Please try again.', 'error')
    
    return render_template('create_program.html')

@app.route('/admin/programs/<int:program_id>/delete')
@login_required
def delete_program(program_id):
    if current_user.account_type != 'Admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    program = SkillsProgram.query.get_or_404(program_id)
    db.session.delete(program)
    db.session.commit()
    flash('Program deleted successfully!', 'success')
    return redirect(url_for('admin_programs'))

@app.route('/admin/news')
@login_required
def admin_news():
    if current_user.account_type != 'Admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    news_items = News.query.order_by(News.publish_date.desc()).all()
    return render_template('admin_news.html', news_items=news_items)

@app.route('/admin/news/create', methods=['GET', 'POST'])
@login_required
def create_news():
    if current_user.account_type != 'Admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        category = request.form.get('category')
        
        new_news = News(
            title=title,
            content=content,
            category=category,
            is_published=True
        )
        db.session.add(new_news)
        db.session.commit()
        flash('News article created successfully!', 'success')
        return redirect(url_for('admin_news'))
    
    return render_template('create_news.html')

@app.route('/admin/news/<int:news_id>/delete')
@login_required
def delete_news(news_id):
    if current_user.account_type != 'Admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    news = News.query.get_or_404(news_id)
    db.session.delete(news)
    db.session.commit()
    flash('News article deleted successfully!', 'success')
    return redirect(url_for('admin_news'))

@app.route('/admin/news/<int:news_id>/toggle')
@login_required
def toggle_news(news_id):
    if current_user.account_type != 'Admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    news = News.query.get_or_404(news_id)
    news.is_published = not news.is_published
    db.session.commit()
    status = "published" if news.is_published else "unpublished"
    flash(f'News article {status} successfully!', 'success')
    return redirect(url_for('admin_news'))

# Password Reset Features
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()
        
        if user:
            token = user.generate_reset_token()
            db.session.commit()
            # In a real application, you would send an email here
            # For demo purposes, we'll show the reset link
            reset_url = url_for('reset_password', token=token, _external=True)
            flash(f'Password reset link generated. In a real app, this would be emailed. Link: {reset_url}', 'info')
        else:
            flash('If that email exists, a reset link has been sent.', 'info')
        
        return redirect(url_for('login'))
    
    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    user = User.query.filter_by(reset_token=token).first()
    
    if not user or user.reset_token_expiry < datetime.utcnow():
        flash('Invalid or expired reset token.', 'error')
        return redirect(url_for('forgot_password'))
    
    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('reset_password.html', token=token)
        
        if len(password) < 8:
            flash('Password must be at least 8 characters long.', 'error')
            return render_template('reset_password.html', token=token)
        
        user.set_password(password)
        user.reset_token = None
        user.reset_token_expiry = None
        db.session.commit()
        
        flash('Password reset successfully! Please login with your new password.', 'success')
        return redirect(url_for('login'))
    
    return render_template('reset_password.html', token=token)

# Enhanced Program Application with Multiple Documents
@app.route('/apply-program/<int:program_id>', methods=['GET', 'POST'])
@login_required
def apply_program(program_id):
    program = SkillsProgram.query.get_or_404(program_id)
    
    if request.method == 'POST':
        motivation_letter = request.form.get('motivation_letter')
        
        # Check if user already applied
        existing_application = ProgramApplication.query.filter_by(
            user_id=current_user.id, program_id=program_id
        ).first()
        
        if existing_application:
            flash('You have already applied for this program', 'error')
            return redirect(url_for('skills_programs'))
        
        new_application = ProgramApplication(
            user_id=current_user.id,
            program_id=program_id,
            motivation_letter=motivation_letter,
            status='Pending'
        )
        
        # Handle file uploads
        uploaded_files = []
        for file_field in ['resume', 'qualifications', 'id_document']:
            file = request.files.get(file_field)
            if file and allowed_file(file.filename):
                filename = f"{current_user.id}_{program_id}_{file_field}_{file.filename}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                setattr(new_application, f'{file_field}_filename', filename)
                uploaded_files.append(filename)
        
        # Handle additional documents
        additional_docs = request.files.getlist('additional_documents')
        additional_files = []
        for doc in additional_docs:
            if doc and allowed_file(doc.filename):
                filename = f"{current_user.id}_{program_id}_additional_{doc.filename}"
                doc.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                additional_files.append(filename)
        
        if additional_files:
            new_application.additional_documents = ','.join(additional_files)
        
        db.session.add(new_application)
        db.session.commit()
        
        flash('Application submitted successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('apply_program.html', program=program)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('home'))

if __name__ == '__main__':
    if not os.path.exists('uploads'):
        os.makedirs('uploads')
    app.run(debug=True, host='0.0.0.0', port=5000)