from pico2d import *

import random
import math
import game_framework
import game_world
from behavior_tree import BehaviorTree, Action, Sequence, Condition, Selector
import common


# zombie Run Speed
PIXEL_PER_METER = (10.0 / 0.3)  # 10 pixel 30 cm
RUN_SPEED_KMPH = 10.0  # Km / Hour
RUN_SPEED_MPM = (RUN_SPEED_KMPH * 1000.0 / 60.0)
RUN_SPEED_MPS = (RUN_SPEED_MPM / 60.0)
RUN_SPEED_PPS = (RUN_SPEED_MPS * PIXEL_PER_METER)

# zombie Action Speed
TIME_PER_ACTION = 0.5
ACTION_PER_TIME = 1.0 / TIME_PER_ACTION
FRAMES_PER_ACTION = 10.0

animation_names = ['Walk', 'Idle']


class Zombie:
    images = None

    def load_images(self):
        if Zombie.images == None:
            Zombie.images = {}
            for name in animation_names:
                Zombie.images[name] = [load_image("./zombie/" + name + " (%d)" % i + ".png") for i in range(1, 11)]
            Zombie.font = load_font('ENCR10B.TTF', 40)
            Zombie.marker_image = load_image('hand_arrow.png')


    def __init__(self, x=None, y=None):
        self.x = x if x else random.randint(100, 1180)
        self.y = y if y else random.randint(100, 924)
        self.load_images()
        self.dir = 0.0      # radian 값으로 방향을 표시
        self.speed = 0.0
        self.frame = random.randint(0, 9)
        self.state = 'Idle'
        self.ball_count = 0
        self.bt=None

        self.tx, self.ty = 1000, 1000
        # 여기를 채우시오.
        self.patrol_locations = [(43, 274), (1118, 274), (1050, 494), (575, 804), (235, 991), (575, 804), (1050, 494),
                                 (1118, 274)]
        self.loc_no = 0

        self.build_behavior_tree()


    def get_bb(self):
        return self.x - 50, self.y - 50, self.x + 50, self.y + 50


    def update(self):
        self.frame = (self.frame + FRAMES_PER_ACTION * ACTION_PER_TIME * game_framework.frame_time) % FRAMES_PER_ACTION
        self.bt.run()


    def draw(self):
        if math.cos(self.dir) < 0:
            Zombie.images[self.state][int(self.frame)].composite_draw(0, 'h', self.x, self.y, 100, 100)
        else:
            Zombie.images[self.state][int(self.frame)].draw(self.x, self.y, 100, 100)
        self.font.draw(self.x - 10, self.y + 60, f'{self.ball_count}', (0, 0, 255))
        Zombie.marker_image.draw(self.tx+25, self.ty-25)



        draw_rectangle(*self.get_bb())
        draw_circle(self.x, self.y,int(PIXEL_PER_METER*7),255,255,0)

    def handle_event(self, event):
        pass

    def handle_collision(self, group, other):
        if group == 'zombie:ball':
            self.ball_count += 1


    def set_target_location(self, x=None, y=None):
        # 여기를 채우시오.
        if x is None or y is None:
            raise ValueError('목적지 좌표가 주어지지 않음')
        self.tx,self.ty=x,y
        return BehaviorTree.SUCCESS



    def distance_less_than(self, x1, y1, x2, y2, r):
        return (x2-x1)**2+(y2-y1)**2 < (PIXEL_PER_METER*r)**2


    def move_little_to(self, tx, ty):
        # 여기를 채우시오.
        self.dir=math.atan2(ty-self.y, tx-self.x)
        dist=game_framework.frame_time*RUN_SPEED_PPS
        self.x+=dist*math.cos(self.dir)*dist
        self.y+=dist*math.sin(self.dir)*dist
        pass



    def move_to(self, r=0.5):
        # 여기를 채우시오.
        self.state='Walk'
        self.move_little_to(self.tx,self.ty)
        if self.distance_less_than(self.x,self.y,self.tx,self.ty,r):
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.RUNNING
        pass



    def set_random_location(self):
        # 여기를 채우시오.
        self.tx,self.ty=random.randint(100,1180),random.randint(100,924)
        return BehaviorTree.SUCCESS


    def if_boy_nearby(self, distance):
        if self.distance_less_than(common.boy.x, common.boy.y, self.x, self.y, 7):
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.FAIL
        pass


    def move_to_boy(self, r=0.5):
        self.state = 'Walk'
        self.move_little_to(common.boy.x, common.boy.y)
        if self.distance_less_than(common.boy.x, common.boy.y, self.x, self.y, r):
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.RUNNING
        pass

    def flee_from_boy(self, r=7):
        self.state = 'Walk'
        self.move_little_to(2*self.x-common.boy.x, 2*self.y-common.boy.y)
        if self.distance_less_than(common.boy.x, common.boy.y, self.x, self.y, r):
            return BehaviorTree.RUNNING
        else:
            return BehaviorTree.SUCCESS
        pass


    def get_patrol_location(self):
        self.tx, self.ty = self.patrol_locations[self.loc_no]
        self.loc_no = (self.loc_no + 1) % len(self.patrol_locations)
        return BehaviorTree.SUCCESS
        pass

    def more_balls_than_boy(self):
        if self.ball_count > common.boy.ball_count:
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.FAIL

    def less_balls_than_boy(self):
        if self.ball_count < common.boy.ball_count:
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.FAIL

    def build_behavior_tree(self):
        a1=Action("목적지 설정",self.set_target_location,500,500)
        a2=Action("목적지 이동",self.move_to)
        root=move_to_target_location=Sequence('지정된 목적지로 이동',a1,a2)


        a3=Action("랜덤 위치 설정",self.set_random_location)
        wander = Sequence('랜덤 위치로 이동', a3, a2)

        c1=Condition('소년이 주변에 있는가',self.if_boy_nearby,7)
        a4=Action('소년 추적',self.move_to_boy)
        a5=Action('다음 순찰 위치 획득',self.get_patrol_location)
        c2=Condition('소년보다 공을 많이 보유하고 있나',self.more_balls_than_boy)
        c3=Condition('소년보다 공을 적게 보유하고 있나',self.less_balls_than_boy)
        a6=Action('소년에게서 도망',self.flee_from_boy)
        flee_from_boy=Sequence('소년보다 공이 적으면 소년에게서 도망',c3,a6)
        follow_boy=Sequence('소년보다 공이 많으면 소년 추적',c2,a4)
        action_selector=Selector('소년이 자신보다 공이 많은지?',follow_boy,flee_from_boy)
        action_boy_if_nearby=Sequence('소년이 근처에 있으면 행동',c1,action_selector)
        patrol=Sequence('소년이 근처에 있으면 추적',a5,a2)
        root=wander_and_lookaround=Selector('루트 노드',action_boy_if_nearby,wander)
        self.bt=BehaviorTree(root)
        pass


