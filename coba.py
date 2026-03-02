import schedule
import time

def job():
    print("I'm learning with Sean, Gevo, and Farisha...")

schedule.every(5).seconds.do(job)

while True:
    schedule.run_pending()
    time.sleep(1)