from mail import send_email

from_name = input('LOCAL-PART (DFLT: support): ')
recipient = input('RECIPIENT: ')
subj = input('SUBJECT: ')
message = input('BODY: ')

send_email(recipient, subj, message, from_name)