# SQL -> Language for databadses -> SQL Alchemy ORM
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)

#setting up the database and model
app.secret_key = 'your_secret_key'  # Change this to a random secret key

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///database.db"
db = SQLAlchemy(app)

class User(db.Model):
    """User accounts."""

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(150), nullable=False)
    todos = db.relationship('Todo', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Todo(db.Model):
    """A task belonging to a user."""

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(200), nullable=False)
    completed = db.Column(db.Integer, default=0)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    def __repr__(self):
        return f'<Task {self.id}>'


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('home'))
        return view(*args, **kwargs)

    return wrapped_view


@app.route('/')
def home():
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')


@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    user = User.query.filter_by(username=username).first()
    if user and user.check_password(password):
        session['username'] = username
        session['user_id'] = user.id
        return redirect(url_for('dashboard'))

    flash('Invalid username or password.')
    return render_template('index.html', error='Invalid username or password.')


@app.route('/register', methods=['POST'])
def register():
    username = request.form['username']
    password = request.form['password']
    user = User.query.filter_by(username=username).first()
    if user:
        flash('Username already exists.')
        return render_template('index.html', error='Username already exists.')

    new_user = User(username=username)
    new_user.set_password(password)
    db.session.add(new_user)
    db.session.commit()
    session['username'] = username
    session['user_id'] = new_user.id
    return redirect(url_for('dashboard'))


@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    if request.method == 'POST':
        task_content = request.form.get('content', '').strip()
        if not task_content:
            flash('Task content cannot be empty.')
        else:
            new_task = Todo(content=task_content, user_id=session['user_id'])
            db.session.add(new_task)
            db.session.commit()
            flash('Task added.')

    tasks = (
        Todo.query.filter_by(user_id=session['user_id'])
        .order_by(Todo.date_created)
        .all()
    )
    return render_template('dashboard.html', username=session['username'], tasks=tasks)


@app.route("/delete/<int:id>")
@login_required
def delete(id):
    task_to_delete = Todo.query.filter_by(id=id, user_id=session['user_id']).first_or_404()
    db.session.delete(task_to_delete)
    db.session.commit()
    flash('Task deleted.')
    return redirect(url_for('dashboard'))


@app.route("/update/<int:id>", methods=["GET", "POST"])
@login_required
def update(id):
    task = Todo.query.filter_by(id=id, user_id=session['user_id']).first_or_404()
    if request.method == "POST":
        task.content = request.form['content']
        db.session.commit()
        flash('Task updated.')
        return redirect(url_for('dashboard'))

    return render_template("update.html", task=task)


@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('user_id', None)
    return redirect(url_for('home'))


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
