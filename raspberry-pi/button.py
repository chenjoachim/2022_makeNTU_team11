import RPi.GPIO as gpio
import time

sense_pin = 24
wait_time = 200
gpio.setmode(gpio.BCM)
btn = 24    #按鈕
gpio.setup(btn, gpio.IN, pull_up_down = gpio.PUD_UP)
#pull_up_down = gpio.PUD_UP 是叫出板板內建上拉電阻，讓按鈕接通電位為0，斷路為1

def btn_event(channel):
    print('button pressed', time.ctime())

gpio.add_event_detect(btn, gpio.FALLING, callback = btn_event, bouncetime = wait_time)

time.sleep(10)  #運行10秒，在這10秒之內按按鈕會印出'button pressed'和當下時間

gpio.remove_event_detect(btn) #偵測模式關閉
gpio.cleanup()
print('Done')
