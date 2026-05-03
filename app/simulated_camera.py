import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import threading
import time

latest_frame = None


# PUBLICADOR (webcam a ROS)
class CameraPublisher(Node):
    def __init__(self):
        super().__init__('camera_publisher')

        self.publisher = self.create_publisher(Image, '/camera/image_raw', 10)
        self.bridge = CvBridge()

        self.cap = cv2.VideoCapture(0)  # cambia el indice si tienes varias cámaras o si la webcam integrada no es la que quieres usar
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
        
        self.timer = self.create_timer(0.1, self.publish_frame)

    def publish_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            return

        msg = self.bridge.cv2_to_imgmsg(frame, encoding='bgr8')
        self.publisher.publish(msg)


# SUSCRIPTOR (ROS a FastAPI)
class CameraSubscriber(Node):
    def __init__(self):
        super().__init__('camera_subscriber')

        self.bridge = CvBridge()

        self.subscription = self.create_subscription(
            Image,
            '/camera/image_raw',  # MISMO topic
            self.callback,
            10
        )

    def callback(self, msg):
        global latest_frame
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
            latest_frame = frame
        except Exception as e:
            self.get_logger().error(f"Error: {e}")


# ARRANQUE ROS (LOS DOS NODOS)
def start_camera_ros():
    rclpy.init()

    publisher = CameraPublisher()
    subscriber = CameraSubscriber()

    executor = rclpy.executors.MultiThreadedExecutor()
    executor.add_node(publisher)
    executor.add_node(subscriber)

    executor.spin()

    publisher.destroy_node()
    subscriber.destroy_node()
    rclpy.shutdown()


# STREAM PARA FASTAPI


def generate_camera_feed_ros():
    global latest_frame

    while True:
        if latest_frame is None:
            time.sleep(0.01)
            continue

        frame = cv2.resize(latest_frame, (480, 270))

        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 40]
        _, buffer = cv2.imencode('.jpg', frame, encode_param)

        frame_bytes = buffer.tobytes()

        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n'
        )

        time.sleep(0.1)  # 10 FPS máximo