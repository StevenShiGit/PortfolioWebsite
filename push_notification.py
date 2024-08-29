from exponent_server_sdk import PushClient
from exponent_server_sdk import PushMessage
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

push_client = PushClient()
smtp_server = 'smtp.ionos.com'
smtp_port = 587

def push_notifications(db):
    next_day = datetime.now() + timedelta(days=1)
    date = next_day.strftime("%Y-%m-%d")
    sql = "SELECT patient_id, start_time, status FROM appointments WHERE date=%s;"
    appts = []
    with db.cursor(dictionary=True) as cursor:
        cursor.execute(sql, (date,))
        appts = cursor.fetchall()
    
    for appt in appts:
        if appt['status'] in ["C", "CS", "d", "dS"]:
            continue
        sql = "SELECT token FROM expo_token WHERE patient_id=%s"
        token_results = []
        with db.cursor() as cursor:
            cursor.execute(sql, (appt['patient_id'],))
            token_results = cursor.fetchall()
        print('number of tokens:', len(token_results))
        for token in token_results:
            message = PushMessage(to=token[0],
                                    title="Appointment Reminder",
                                    body='You have an appointment at ' + appt['start_time'] + ' tomorrow!',
                                    sound='default')
            try:
                response = push_client.publish(message)
                print("Notification sent successfully: " + str(response))
            except Exception as e:
                print("Failed to send notification: " + str(e))
        
def email_notifications(db):
    next_day = datetime.now() + timedelta(days=1)
    date = next_day.strftime("%Y-%m-%d")
    sql = "SELECT patient_id, start_time, reason, status FROM appointments WHERE date=%s;"
    appts = []
    with db.cursor(dictionary=True) as cursor:
        cursor.execute(sql, (date,))
        appts = cursor.fetchall()
    
    emails = []
    for appt in appts:
        if appt['status'] in ["C", "CS", "d", "dS"]:
            continue
        
        sql = "SELECT email_address, first_name FROM patients WHERE id=%s;"
        patient = None
        with db.cursor(dictionary=True) as cursor:
            cursor.execute(sql, (appt['patient_id'],))
            patient = cursor.fetchone()
            email_address = patient.get('email_address')
            if not email_address: continue
        
        reason = appt['reason'].lower()

        appt_type = []
        # you have an appointment for ...
        if reason.find("ecg") != -1:
            appt_type.append("an electrocardiogram")
        if reason.find("holter") != -1:
            appt_type.append("holter monitoring")
        if reason.find("est") != -1 and reason.find("request") == -1 and reason.find("test") == -1:
            appt_type.append("an exercise stress test")
        if reason.find("f.u") != -1 or reason.find("f/u") != -1:
            if (reason.find("phone") != -1):
                appt_type.append("a follow up call")
            elif (reason.find("virtual") != -1):
                appt_type.append("a virtual follow up")
            elif (reason.find("person")):
                appt_type.append("an in-person follow up")
        if reason.find("virtual consult") != -1:
            appt_type.append("a virtual consultation")
        if reason.find("np") == 0:
            if (reason.find("virtual") != -1):
                appt_type.append("a virtual consultation")
            elif (reason.find("person") != -1):
                appt_type.append("an in-person consultation")
            else:
                appt_type.append("a consultation")
        if reason.find("echo") != -1:
            if (reason.find("contrast") != -1):
                appt_type.append("a contrast echocardiogram")
            elif (reason.find("stress") != -1):
                appt_type.append("a stress echocardiogram")
            else:
                appt_type.append("an echocardiogram")
        if reason.find("lung scan") != -1:
            appt_type.append("a lung scan")
    
        emails.append({
            'email_address': email_address,
            'start_time': appt['start_time'],
            'first_name': patient['first_name'],
            'appt_type': appt_type
            })
    
    print('emails', emails)

    for email_data in emails:
        sender_email = 'orhc@oakridgesheartclinic.com'
        recipient_email = email_data['email_address']
        username = 'orhc@oakridgesheartclinic.com'
        password = 'xu%tCyKk@7ss8K'

        message = MIMEMultipart()
        message['From'] = sender_email
        message['To'] = recipient_email
        message['Subject'] = 'Appointment Reminder'

        # print(email_data['appt_type'])

        body = "Hi " + email_data['first_name'].title() + ', \n\nJust a friendly reminder that you have an appointment tomorrow at ' + email_data['start_time'] + ". "
        if len(email_data['appt_type']) == 1:
            body += "\nYour appointment is for " + email_data['appt_type'][0] + "."
        elif len(email_data['appt_type']) == 2:
            body += "\nYour appointment is for " + email_data['appt_type'][0] + " and " + email_data['appt_type'][1] + "."
        elif len(email_data['appt_type']) > 2:
            body += "\nYour appointment is for "
            for i in range(len(email_data['appt_type']) - 1):
                body += email_data['appt_type'][i] + ", "
            body += "and " + email_data['appt_type'][-1] + "."

        body += "\nPlease call us if you'd like to cancel or reschedule your appointment.\n\nThank you,\n\nOak Ridges Heart Clinic\n403-13291 Yonge Street, Richmond Hill, ON L4E 4L6\n905-751-2941"
        # print(body)
        message.attach(MIMEText(body, 'plain'))

        try:
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(username, password)
            server.sendmail(sender_email, recipient_email, message.as_string())
            print('Email sent successfully!')
        except Exception as e:
            print(f'Error: {e}')
        finally:
            server.quit()