from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from functools import wraps
from datetime import datetime, timedelta
from datetime import timedelta
from sqlalchemy import Date
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_migrate import Migrate
from dotenv import load_dotenv
from mail import send_email
from werkzeug.utils import secure_filename
import os

load_dotenv()

db_uri = os.getenv('DB_URI')

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = db_uri
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
app.config['REMEMBER_COOKIE_DURATION'] = timedelta(hours=1)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['UPLOAD_FOLDER_LIVRE'] = 'static/uploads_livre'

db = SQLAlchemy(app)

migrate = Migrate(app, db)  

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'admin_login'
login_manager.logon_message_category = 'danger'
login_manager.login_message = "Vous devez vous connecter pour accéder à cette page."

# moi
class Livre(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    isbn = db.Column(db.String(256), unique=True, nullable=False)
    author = db.Column(db.String(256), nullable=False)
    title = db.Column(db.String(256), nullable=False)
    publication_date = db.Column(Date, nullable=False) 
    genre = db.Column(db.String(256), nullable=False)
    number = db.Column(db.Integer)
    status = db.Column(db.String(256), nullable=False)
    description = db.Column(db.Text)
    image_filename = db.Column(db.String(256))
  
emprunts = db.Table('emprunts',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('livre_id', db.Integer, db.ForeignKey('livre.id'), primary_key=True),
    db.Column('date_emprunt', db.Date, nullable=False),
    db.Column('date_retour', db.Date, nullable=False)
)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(256), nullable=False)
    adresse = db.Column(db.String(256), nullable=False)
    username = db.Column(db.String(256), unique=True, nullable=False)
    email = db.Column(db.String(256), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    image_filename = db.Column(db.String(256))
    livres = db.relationship('Livre', secondary=emprunts, backref=db.backref('users', lazy=True))
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(256), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
#  finmmoi   
@login_manager.user_loader
def load_user(user_id):
    user = User.query.get(int(user_id))
    if user is None:
        user = Admin.query.get(int(user_id))
    return user
        
        
@app.route('/admin', methods=['GET', 'POST'])
#@admin_required
@login_required
def admin_index():
    is_admin = isinstance(current_user, Admin)
    if not is_admin:
        return redirect(url_for('index'))
    livres = Livre.query.all()
    return render_template('admin_base.html', livres=livres,is_admin=is_admin)
# moi
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(url_for('admin_index'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = Admin.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user,remember=True)
            return redirect(url_for('admin_index'))     
        else:
            flash('Nom d\'utilisateur ou mot de passe incorrect', 'danger')
            return redirect(url_for('admin_login'))
    return render_template('admin_login.html')
# finmoi

# Route pour insérer un nouvel étudiant
@app.route('/admin/insert', methods = ['POST'])
def insert():
    if request.method == "POST":
        isbn = request.form['isbn']
        author = request.form['author']
        title = request.form['title']
        publication_date = request.form['publish']
        genre = request.form['genre']
        number = request.form['number']
        status = request.form['status']
        description = request.form['description']
        image_filename = request.files.get('image')
        livre = Livre(isbn=isbn, author=author, title=title, publication_date=publication_date, genre=genre, number=number, status=status, description=description)
        if image_filename:
            filename = secure_filename(image_filename.filename)
            image_filename.save(os.path.join(app.config['UPLOAD_FOLDER_LIVRE'], filename))
            livre.image_filename = filename
        db.session.add(livre)
        db.session.commit()
        flash("Insertion réussie...", 'success')
        return redirect(url_for('admin_index'))

# Route pour supprimer un livre
@app.route('/admin/delete/<int:id_data>', methods = ['GET'])
def delete(id_data):
    livre = Livre.query.get(id_data)
    db.session.delete(livre)
    db.session.commit()
    flash("Suppression réussie", 'success')
    return redirect(url_for('admin_index'))

# Route pour mettre à jour les informations d'un livre
@app.route('/admin/update', methods= ['POST', 'GET'])
def update():
    if request.method == 'POST':
        id_data = int(request.form['id'])
        isbn = request.form['isbn']
        author = request.form['author']
        title = request.form['title']
        publication_date = request.form['publish']
        genre = request.form['genre']
        number = request.form['number']
        status = request.form['status']
        description = request.form['description']
        image_filename = request.files.get('image')
        livre = Livre.query.get(id_data)
        livre.isbn = isbn
        livre.author = author
        livre.title = title
        livre.publication_date = publication_date
        livre.genre = genre
        livre.number = number
        livre.status = status
        livre.description = description
        if image_filename:
            filename = secure_filename(image_filename.filename)
            image_filename.save(os.path.join(app.config['UPLOAD_FOLDER_LIVRE'], filename))
            livre.image_filename = filename
        db.session.commit()
        flash("Mise à jour réussie...", 'success')
        return redirect(url_for('admin_index'))

# partie du code permet de filtrer les livres dans la base de données en
# fonction d'un terme de recherche fourni par l'utilisateur. 
# Il recherche des correspondances partielles dans les champs `title`, `author` et `genre` 
# des livres, et retourne les résultats qui satisfont ces critères.

@app.route('/', methods=['GET'])
def index():
    is_admin = isinstance(current_user, Admin)
    # Récupère les paramètres de recherche et de statut
    recherche = request.args.get('recherche')
    status = request.args.get('status')

    # Commence avec une requête qui récupère tous les livres disponibles
    query = Livre.query

    # Filtre la requête en fonction des critères de recherche
    if recherche:
        search = "%{}%".format(recherche)
        query = query.filter(db.or_(
            Livre.title.ilike(search),
            Livre.author.ilike(search),
            Livre.genre.ilike(search)
        ))

    # Applique le filtre de statut si nécessaire
    if status:
        query = query.filter_by(status=status)
    livres = query.all()
    return render_template('index.html', livres=livres, is_admin=is_admin, user=current_user)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('profile'))
    if request.method == 'POST':
        name = request.form.get('name')
        username = request.form.get('username')
        email = request.form.get('email')
        adresse = request.form.get('adresse')
        image_file = request.files.get('image_file')
        password = request.form.get('password')
        confirm_password = request.form.get('confirmpass')
        if password != confirm_password:
            flash('Les mots de passe ne correspondent pas', 'danger')
            return redirect(url_for('register'))
        user = User.query.filter_by(username=username).first()
        if user is not None:
            flash('Ce nom d\'utilisateur existe déjà', 'danger')
            return redirect(url_for('register'))
        new_user = User(name=name,email=email,username=username,adresse=adresse)
        if image_file:
            filename = secure_filename(image_file.filename)
            image_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            new_user.image_filename = filename
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user)
        flash('Inscription réussie', 'success')
        return redirect(url_for('profile'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('profile'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user, remember=True)
            flash('Connexion réussie', 'success')
            return redirect(url_for('profile'))
        else:
            flash('Nom d\'utilisateur ou mot de passe incorrect', 'danger')
            return redirect(url_for('login'))
    return render_template('login.html')


@app.route('/profile')
@login_required
def profile():
    image_filename = current_user.image_filename
    return render_template('profile.html',  image_filename=image_filename)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))


@app.route('/livre/<int:livre_id>', methods=['GET'])
def livre_detail(livre_id):
    livre = Livre.query.get(livre_id)
    return render_template('livre_base.html', livre=livre)


@app.route('/emprunt/<int:id_livre>', methods=['POST'])
@login_required
def emprunt(id_livre):
    livre = Livre.query.get_or_404(id_livre)
    if livre.number > 0:
        new_emprunt = {
            'user_id': current_user.id,
            'livre_id': livre.id,
            'date_emprunt': datetime.today(),
            'date_retour': datetime.today() + timedelta(days=14)  # Exemple de période d'emprunt de 14 jours
        }
        db.session.execute(emprunts.insert().values(new_emprunt))
        
        livre.number -= 1
        if livre.number == 0:
            livre.status = 'borrowed'
        
        db.session.commit()
        flash('Vous avez emprunté le livre avec succès.', 'success')
        
        # Envoie un e-mail à l'utilisateur
        send_email(to_email=current_user.email, date_retour=new_emprunt['date_retour'], username=current_user.username)
    else:
        flash('Ce livre n\'est pas disponible pour le moment.', 'danger')
    
    return redirect(url_for('livre_detail', livre_id=livre.id))

# moi
@app.route('/emprunts_user/<int:user_id>')
@login_required
def emprunts_user(user_id):
    # Récupère l'utilisateur par son ID
    user = User.query.get_or_404(user_id)
    
    # Récupère les emprunts associés à l'utilisateur sous forme de liste de tuples
    user_emprunts = db.session.query(
        Livre.id,
        Livre.title,
        emprunts.c.date_emprunt,
        emprunts.c.date_retour
    ).join(emprunts, emprunts.c.livre_id == Livre.id).filter(
        emprunts.c.user_id == user.id
    ).all()
    
    # Renvoie le template avec la liste des emprunts
    return render_template('emprunts_user.html', emprunts=user_emprunts)

# fin moi


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
