#!/home/hym/anaconda3/envs/myenv38/bin/python

import heapq
import random
import json, os, logging
from point import Point
from collections import defaultdict

logger = logging.getLogger(__name__)

class Robot:
    def __init__(self, robot_id, robot_num):
        # 参数设置：
        self.x_range = (0, 10)
        self.y_range = (0, 10)
        self.a_range = (3, 4) #(2, 3)

        # 属性：
        self.ID = robot_id
        self.speed = 5 # 移动速度
        self.robot_num = robot_num
        self.robots = defaultdict(list) # 所有机器人的属性
        # self.tasks = [] # 所有任务信息
        # self.topology = topology  # 共享的拓扑对象
        # ===== 动态任务执行状态 =====
        self.status = 'available'  # 'available' 或 'busy'
        self.current_task_id = None          # 当前执行任务 ID
        self.task_finish_time = float('inf') # 当前任务预计完成时间
        self.assignment_time = -1.0          # 被分配任务的时刻
        self.available_since_time = 0.0      # 开始进入 available 状态的时刻 

        # 自定义状态文件路径（可按需修改）
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.status_file = os.path.join(base_dir, f'state/robot_{self.ID}_info.json')
        
        # 尝试加载历史状态（根据ID，如果文件中存有此ID的机器人信息，则根据文件信息创建，否则随机创建）
        if self.load_robot_info():
            logger.info(f"Robot {self.ID} loaded status from {self.status_file}")
        else:
            logger.info(f"Robot {self.ID} no saved status found, initializing randomly")
            self.position = self._init_position()
            self.ability = self._init_ability()

    # ===== 动态：分配任务（事件驱动模式下调用） =====
    def assign_task(self, task_id, finish_time, current_time):
        """提交并锁定一个任务分配"""
        if self.status == 'available':
            self.status = 'busy'
            self.current_task_id = task_id
            self.task_finish_time = finish_time
            self.assignment_time = current_time # [使用] 记录分配时刻
            print(f"(Robot {self.ID} State @ T={current_time:.2f}: Assigned Task {task_id}, status -> busy)")
        else:
            print(f"[WARNING] @ T={current_time:.2f}: Robot {self.ID} is already busy but received a new assignment!")

    # ===== 动态：完成任务（事件驱动模式下调用） =====
    def complete_task(self, current_time):
        """完成当前任务，更新状态为空闲
            current_time 为任务完成时间 """
        print(f"(Robot {self.ID} State @ T={current_time:.2f}: Completed Task {self.current_task_id}, status -> available)")
        self.status = 'available'
        self.current_task_id = None
        self.task_finish_time = float('inf')
        self.assignment_time = -1.0
        self.available_since_time = current_time # [使用] 记录变为空闲的时刻
        
        # [可选逻辑] 更新机器人的物理位置到刚刚完成的任务地点
        # self.position = new_position 
        # (这需要从 Task 对象获取位置信息，可以在 on_task_completion 中处理)

    def get_other_robots_attribute(self, robots):
        for robot in robots:
            robot_id = robot.ID
            #logger.info(f"我是{self.ID}，我收到了{robot_id}的消息")
            # 如果机器人 ID 不存在，初始化一个空列表
            if robot_id not in self.robots:
                self.robots[robot_id] = []
            # 更新到对应机器人的列表
            self.robots[robot_id] = {
            "position": {
                "x": robot.position.x,
                "y": robot.position.y,
                #"z": robot.position.z
            },
            "ability": robot.ability,
            "speed": robot.speed
            }

    def save_robot_info(self):
        data = {
            "ID": self.ID,
            "position": {
                "x": self.position.x,
                "y": self.position.y,
                #"z": self.position.z
            },
            "ability": self.ability,
            "speed": self.speed
        }
        try:
            # 确保目录存在
            dir_path = os.path.dirname(self.status_file)
            if not os.path.exists(dir_path):
                os.makedirs(dir_path, exist_ok=True)  # 递归创建目录

            with open(self.status_file, 'w') as f:
                json.dump(data, f)
            logger.info(f"Robot {self.ID} status saved to {self.status_file}")
        except Exception as e:
            logger.info(f"Failed to save robot {self.ID} status: {e}")

    def load_robot_info(self):
        if os.path.exists(self.status_file):
            try:
                with open(self.status_file, 'r') as f:
                    data = json.load(f)
                if data.get("ID") == self.ID:
                    pos = data["position"]
                    self.position = Point(x=pos["x"], y=pos["y"], z=pos["z"])
                    self.ability = data["ability"]
                    self.speed = data["speed"]
                    return True
            except Exception as e:
                logger.info(f"Failed to load robot {self.ID} status: {e}")
        return False

    # 随机初始化位置    
    def _init_position(self):   
        return Point(x=random.uniform(*self.x_range), y=random.uniform(*self.y_range), z=0)
    
    # 随机初始化智能体能力    
    def _init_ability(self):   
        return random.uniform(*self.a_range)

    def get_robot_state(self):
         logger.info(f"Robot {self.ID} publishing position: ({self.position.x}, {self.position.y}), ability: {self.ability}, speed: {self.speed}")

    # def get_neighbors(self):
    #     return self.topology.get_neighbors(self.ID)

    # def sense_neighbors(self, all_robots):
    #     # 从同进程变量中直接读取邻居机器人对象，避免通信延迟
    #     for nbr_id in self.get_neighbors():
    #         self.neighbor_states[nbr_id] = all_robots[nbr_id].get_state()

    def get_state(self):
        # 返回自身状态字典
        return {
            'position': self.position,
            'ability': self.ability,
        }

if __name__ == '__main__':
    robot_num = 3
    robots = [Robot(i, robot_num) for i in range(robot_num)]
    event_queue = []

    # 给第一个机器人分配一个任务，执行时间 5 秒
    robots[0].assign_task(task_id=101, start_time=0.0, duration=5.0, event_queue=event_queue)

    while event_queue:
        event_time, event_type, event_data = heapq.heappop(event_queue)
        print(f"[时间 {event_time}] 事件: {event_type}, 数据: {event_data}")
        if event_type == "ROBOT_COMPLETION":
            rid, tid = event_data
            robots[rid].complete_task()



# if __name__ == '__main__':
#     # 模拟创建3个机器人
#     robot_num = 3
#     robots = []

#     for i in range(robot_num):
#         r = Robot(robot_id=i+1, robot_num=robot_num)
#         r.get_robot_state()
#         robots.append(r)

#     logger.info("\n=== 修改第一个机器人状态并保存 ===")
#     first_robot = robots[0]
#     # 手动修改第一个机器人位置和能力
#     first_robot.position = Point(5.5, 6.6, 0)
#     first_robot.ability = 2.9
#     first_robot.speed = 7
#     # first_robot.get_robot_state()

#     # 保存状态
#     first_robot.save_robot_info()

#     logger.info("\n=== 重新加载第一个机器人状态 ===")
#     r_reload = Robot(robot_id=1, robot_num=robot_num)
#     r_reload.get_robot_state()

#     # 验证加载的状态是否正确
#     assert r_reload.position.x == 5.5
#     assert r_reload.position.y == 6.6
#     assert abs(r_reload.ability - 2.9) < 1e-6
#     assert r_reload.speed == 7
#     logger.info("Reloaded robot state verified successfully.")



