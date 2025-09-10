# importing libraries 
from flask import Flask 
from flask_mail import Mail, Message 

app = Flask(__name__) 
mail = Mail(app) # instantiate the mail class 

# configuration of mail 
app.config['MAIL_SERVER']='smtp.gmail.com'
app.config['MAIL_PORT'] = 465
app.config['MAIL_USERNAME'] = 'mintok2000@gmail.com'
app.config['MAIL_PASSWORD'] = 'ptyg vsyo cjsu resi'
app.config['MAIL_USE_TLS'] = False
app.config['MAIL_USE_SSL'] = True
mail = Mail(app) 

def send_email(to_email, date_retour, username):
    try:
        msg = Message('Délais', sender='mintok2000@gmail.com', recipients=[to_email])
        msg.body = f"""Bonjour {username}, votre prêt a été établi avec succès.
        Nous tenons à vous rappeler la date de retour du livre le {date_retour}.
        """
        mail.send(msg)
        return 'E-mail sent successfully!'
    except Exception as e:
        return str(e)
