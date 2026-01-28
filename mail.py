import os
import requests
def send_email(recipient, subject, text, from_name='support'):
	'''
		from_name: the name that the email is sending from e.g support, noreply, etc
	
	'''
	return requests.post(
  		"https://api.mailgun.net/v3/mg.educationgo.org/messages",
  		auth=("api", '4040cbc4a80c1a03cbebf769869aff4f-08c79601-a980f525'),
  		data={"from": f"EducationGo <{from_name}@educationgo.org>",
			"to": recipient,
  			"subject": subject,
  			"text": text})

EMAIL_USER = "reminder.notification.bot@gmail.com"
EMAIL_PASSWORD = "epcb ujuu mrst gybh"

import smtplib
from email.message import EmailMessage

def send_notification( m, email, subj = 'New Text'):
    msg = EmailMessage()
    msg.set_content(m)

    msg['From'] = 'EducationGo <reminder.notification.bot@gmail.com>' # 'email@address.com'
    msg['To'] = email
    msg['Subject'] = subj

    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login(EMAIL_USER, EMAIL_PASSWORD)

    server.send_message(msg)
    server.quit()

