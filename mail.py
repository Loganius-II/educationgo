import os
import requests
def send_email(recipient, subject, text, from_name='support'):
	'''
		from_name: the name that the email is sending from e.g support, noreply, etc
	
	'''
	return requests.post(
  		"https://api.mailgun.net/v3/mg.educationgo.org/messages",
  		auth=("api", 'XXXXXXXXXXXXXXXXXX'),
  		data={"from": f"EducationGo <{from_name}@XXXXXXX>",
			"to": recipient,
  			"subject": subject,
  			"text": text})

EMAIL_USER = "XXXXXXXXXXXXXXXXXXXXXX"
EMAIL_PASSWORD = XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
import smtplib
from email.message import EmailMessage

def send_notification( m, email, subj = 'New Text'):
    msg = EmailMessage()
    msg.set_content(m)

    msg['From'] = 'XXXXXXXXXXXXXXXXXXXXXXX' # 'email@address.com'
    msg['To'] = email
    msg['Subject'] = subj

    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login(EMAIL_USER, EMAIL_PASSWORD)

    server.send_message(msg)
    server.quit()

