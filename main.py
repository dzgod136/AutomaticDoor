import os.path #quản lý thư mục
import threading # tạo luồng để xử lý dữ liệu k làm treo gdien chính
import datetime
import pickle
import tkinter as tk # tạo giao dien(GUI)
import cv2
from PIL import Image, ImageTk
import face_recognition
import util # xử lý nhãn ảnh và nút bấm
from test import face_test
import serial # giao tiếp với arduino
import time

class App:
    def __init__(self):
        self.arduino = None
        self.button_state = 1
        self.ui_shown = False  # Biến kiểm tra giao diện đã hiển thị hay chưa
        self.servo_position = 0  # Biến theo dõi vị trí servo
        self.last_detected_time = None  # Lưu thời gian lần cuối phát hiện người
        self.servo_wait_time = 10  # Thời gian đợi sau khi phát hiện người (10 giây)
        self.password = "111111"

        try:
            self.arduino = serial.Serial('COM3', 9600, timeout=1)
            if self.arduino.is_open:
                arduino_status = "Arduino CONNECTED"
            else:
                arduino_status = "Arduino NOT CONNECTED"
        except serial.SerialException as e:
            self.arduino = None
            arduino_status = "Arduino NOT CONNECTED: " + str(e)

        self.main_window = tk.Tk()
        self.main_window.geometry("1200x700")
        self.main_window.title("Door opening system")

        # Tiêu đề chính
        self.login_status_label = tk.Label(self.main_window, text="DOOR OPENING SYSTEM - TEAM 16", font=("Arial", 16))
        self.login_status_label.place(x=750, y=50)

        # Trạng thái đăng nhập
        self.login_status_label = tk.Label(self.main_window, text="Logged out", font=("Arial", 16))
        self.login_status_label.place(x=750, y=90)

        # Trạng thái kết nối Arduino
        self.arduino_status_label = tk.Label(self.main_window, text=arduino_status, font=("Arial", 16))
        self.arduino_status_label.place(x=750, y=130)

        # Tạo nút Login
        self.login_button_main_window = util.get_button(self.main_window, 'Login', '#1d3557', self.login)
        self.login_button_main_window.place(x=750, y=350)

        # Nạp hình ảnh cho nút Login
        self.login_icon = Image.open("images/login.png")
        self.login_icon = self.login_icon.resize((40, 40))  # Đặt kích thước hình ảnh
        self.login_icon = ImageTk.PhotoImage(self.login_icon)

        # Tạo Label để hiển thị hình ảnh và đặt nó gần nút Login
        self.login_icon_label = tk.Label(self.main_window, image=self.login_icon)
        self.login_icon_label.place(x=700, y=350)  # Điều chỉnh tọa độ sao cho hình ảnh gần nút

        # Tạo nút Logout
        self.logout_button_main_window = util.get_button(self.main_window, 'Logout', '#e63946', self.logout)
        self.logout_button_main_window.place(x=750, y=450)

        # Nạp hình ảnh cho nút Logout
        self.logout_icon = Image.open("images/logout.png")
        self.logout_icon = self.logout_icon.resize((30, 30))  # Đặt kích thước hình ảnh
        self.logout_icon = ImageTk.PhotoImage(self.logout_icon)

        # Tạo Label để hiển thị hình ảnh và đặt nó gần nút Logout
        self.logout_icon_label = tk.Label(self.main_window, image=self.logout_icon)
        self.logout_icon_label.place(x=700, y=450)  # Điều chỉnh tọa độ sao cho hình ảnh gần nút

        # Tạo nút đăng ký người dùng mới
        self.register_new_user_button_main_window = util.get_button(self.main_window, 'New user? Register!', '#a8dadc',
                                                                    self.register_check_new_user, fg='black')
        self.register_new_user_button_main_window.place(x=750, y=550)
        #self.confirm_button = tk.Button(self.password_window, text="Confirm", command=self.verify_registration_password)

        # Webcam
        self.webcam_label = util.get_img_label(self.main_window)
        self.webcam_label.place(x=10, y=0, width=700, height=700)
        self.add_webcam(self.webcam_label)

        # Thư mục và đường dẫn file
        self.db_dir = './db'
        if not os.path.exists(self.db_dir):
            os.mkdir(self.db_dir)

        self.log_path = './log.txt'
        self.thread_running = True
        self.arduino_thread = threading.Thread(target=self.read_arduino_button_thread)
        self.arduino_thread.start()

    def add_webcam(self, label):
        self.cap = cv2.VideoCapture(0)
        self._label = label
        self.process_webcam()

    def process_webcam(self):
        ret, frame = self.cap.read()
        if not ret:
            print("Failed to grab frame")
            return

        frame = cv2.flip(frame, 1)
        self.most_recent_capture_arr = frame
        img_ = cv2.cvtColor(self.most_recent_capture_arr, cv2.COLOR_BGR2RGB)
        self.most_recent_capture_pil = Image.fromarray(img_)
        imgtk = ImageTk.PhotoImage(image=self.most_recent_capture_pil)
        self._label.imgtk = imgtk
        self._label.configure(image=imgtk)

        self._label.after(20, self.process_webcam)

    start_time = None



    def register_check_new_user(self):
        # Mở cửa sổ yêu cầu mật khẩu
        self.password_window = tk.Toplevel(self.main_window)
        self.password_window.geometry("400x200")
        self.password_window.title("Enter Password")

        # Label và Entry để người dùng nhập mật khẩu
        self.password_label = tk.Label(self.password_window, text="Enter your password to register:")
        self.password_label.pack(pady=20)

        self.password_entry = tk.Entry(self.password_window, show="*")  # Ẩn mật khẩu bằng dấu "*"
        self.password_entry.pack(pady=10)

        # Nút xác nhận mật khẩu
        self.confirm_button = tk.Button(self.password_window, text="Confirm", command=self.verify_registration_password)
        self.confirm_button.pack(pady=10)

    def verify_registration_password(self):
        # Lấy mật khẩu người dùng nhập vào
        entered_password = self.password_entry.get()

        # Kiểm tra mật khẩu
        if entered_password == self.password:
            self.password_window.destroy()
            # Nếu mật khẩu đúng, cho phép đăng ký người dùng mới
            self.register_new_user()

        else:
            # Nếu mật khẩu sai, hiển thị thông báo
            util.msg_box('Access Denied', 'Incorrect password. You cannot register a new user.')
            self.password_window.destroy()

    def read_arduino_button_thread(self):
        start_time = None  # Biến lưu thời gian bắt đầu vượt ngưỡng
        is_over_threshold = False  # Cờ kiểm tra trạng thái khoảng cách

        while self.thread_running:
            if self.arduino is not None and self.arduino.in_waiting > 0:
                line = self.arduino.readline().decode('utf-8').strip()

                if line.startswith("DISTANCE"):  # Dữ liệu từ cảm biến Ultrasonic
                    try:
                        distance = int(line.split(":")[1].strip())  # Lấy giá trị khoảng cách
                    except ValueError:
                        print(f"Invalid distance value: {line}")
                        continue
                    print(distance)
                    if distance > 20:
                        if self.start_time is None:
                            self.start_time = time.time()
                    else:
                        self.start_time = None
                    if self.start_time is not None:
                        elasped_time = time.time() - self.start_time
                        if elasped_time >=5 :
                            if self.servo_position !=0:
                                self.servo_position = 0
                                self.arduino.write(b'SERVO 0\n')
                            self.start_time = None

    def login(self):
        label = face_test(
            image=self.most_recent_capture_arr,
            model_dir='./resources/anti_spoof_models',
            device_id=0
        )

        if label == 1:
            name = util.recognize(self.most_recent_capture_arr, self.db_dir)
            if name in ['unknown_person', 'no_persons_found']:
                util.msg_box('Ups...', 'Unknown user. Please register new user or try again.')
            else:
                self.button_state = 3
                #util.msg_box('Welcome back!', 'Welcome, {}.'.format(name))

                if self.arduino is not None:
                    self.arduino.write(b'SERVO 90\n')  # Gửi tín hiệu servo quay 90 độ khi đăng nhập
                    self.servo_position = 1
                    time.sleep(1)  # Đợi 1 giây để servo quay hoàn toàn

                with open(self.log_path, 'a') as f:
                    f.write('{},{},in\n'.format(name, datetime.datetime.now()))
                self.login_status_label.config(text="Logged in as {}.".format(name))
                return True

        else:
            util.msg_box('ALARM ACTIVATED', "Don't cheat me!")

    def logout(self):
        label = face_test(
            image=self.most_recent_capture_arr,
            model_dir='./resources/anti_spoof_models',
            device_id=0
        )

        if label == 1:
            name = util.recognize(self.most_recent_capture_arr, self.db_dir)
            if name in ['unknown_person', 'no_persons_found']:
                util.msg_box('Ups...', 'Unknown user. Please register new user or try again.')
            else:
                self.button_state = 2
                #util.msg_box('Farewell', 'Take care, {}.'.format(name))
                with open(self.log_path, 'a') as f:
                    f.write('{},{},out\n'.format(name, datetime.datetime.now()))

                if self.arduino is not None:
                    self.arduino.write(b'SERVO 0\n')  # Gửi tín hiệu servo quay 0 độ khi logout
                    self.servo_position = 0
                    time.sleep(1)  # Đợi 1 giây để servo quay hoàn toàn

                self.login_status_label.config(text="Logged out")
        else:
            util.msg_box('ALARM ACTIVATED', "Don't cheat me!")

    def register_new_user(self):
        self.register_new_user_window = tk.Toplevel(self.main_window)
        self.register_new_user_window.geometry("1200x520+370+120")

        self.accept_button_register_new_user_window = util.get_button(self.register_new_user_window, 'Accept',
                                                                      '#a8dadc', self.accept_register_new_user,
                                                                      fg='black')
        self.accept_button_register_new_user_window.place(x=750, y=300)

        self.try_again_button_register_new_user_window = util.get_button(self.register_new_user_window, 'Try again',
                                                                         '#e63946', self.try_again_register_new_user)
        self.try_again_button_register_new_user_window.place(x=750, y=400)

        self.capture_label = util.get_img_label(self.register_new_user_window)
        self.capture_label.place(x=10, y=0, width=700, height=500)

        self.add_img_to_label(self.capture_label)

        self.entry_text_register_new_user = util.get_entry_text(self.register_new_user_window)
        self.entry_text_register_new_user.place(x=750, y=150)

        self.text_label_register_new_user = util.get_text_label(self.register_new_user_window, 'Who are you?')
        self.text_label_register_new_user_window.place(x=750, y=70)

    def try_again_register_new_user(self):
        self.register_new_user_window.destroy()

    def add_img_to_label(self, label):
        imgtk = ImageTk.PhotoImage(image=self.most_recent_capture_pil)
        label.imgtk = imgtk
        label.configure(image=imgtk)

        self.register_new_user_capture = self.most_recent_capture_arr.copy()

    def start(self):
        try:
            self.main_window.mainloop()
        finally:
            self.thread_running = False
            self.arduino_thread.join()
            if self.arduino is not None:
                self.arduino.close()

    def accept_register_new_user(self):
        name = self.entry_text_register_new_user.get(1.0, "end-1c")

        embeddings = face_recognition.face_encodings(self.register_new_user_capture)[0]

        file = open(os.path.join(self.db_dir, '{}.pickle'.format(name)), 'wb')
        pickle.dump(embeddings, file)

        util.msg_box('Success!', 'User was registered successfully!')

        self.register_new_user_window.destroy()


if __name__ == "__main__":
    app = App()
    app.start()
