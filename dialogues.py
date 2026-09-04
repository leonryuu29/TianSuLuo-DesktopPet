# -*- coding: utf-8 -*-
"""
天素罗（长崎素世炸虾玩偶）台词库
包含：
- 语癖体系：
  * 高兴/日常：“哦耶！”、“好人类”
  * 被欺负/悬空/强烈惊吓时：“坏人类！”、“哦漏！”；“乔里亚！”仅作为受惊/委屈急眼时的罕见情绪爆发词使用
  * 极度喜欢吃薯片（乐事、品客等经典弧形香脆马鞍薯片片）
  * 满口可爱叠词（“薯片片”、“摸摸头头”、“肚肚”、“小脚脚”、“痛痛”、“怕怕”、“贴贴”）
- 飞檐走壁蜘蛛侠模式台词
- 全屏点击投喂/捡薯片互动台词
- 退出温情仪式感台词
- 独立托盘：硬件与 CPU 负载监控联动台词
- 双宠物同屏社交互动剧场
"""

import random

# 转圈圈台词（超兴奋）
SPIN_QUOTES = [
    "哦耶！天素罗转圈圈啦！转呀转呀好开心心！",
    "哦耶！好人类快看天素罗转圈圈，像一颗金黄炸虾陀螺！",
    "转圈圈哦耶！好人类也跟天素罗一起转转转吧！",
    "哦耶！转完一整圈，天素罗的肚肚还是圆滚滚的！",
    "转圈圈转得天素罗小脚脚都飘起来啦！哦耶！",
]

# 弹跳欢呼台词
JUMP_QUOTES = [
    "哦耶！天素罗高高跳起来啦！蹦蹦跳跳！",
    "哦耶！好人类加油！天素罗为你跳跳加油！",
    "蹦跳一下，多吃两片乐事大薯片片！哦耶！",
]

# 点击互动台词（高兴/日常/轻微戳戳）
CLICK_QUOTES = [
    "哦耶！好人类摸摸天素罗的头头，好舒服服~",
    "哦耶！天素罗最喜欢跟好人类贴贴啦！",
    "哦耶！好人类今天也要开开心心哦！",
    "哦耶！天素罗圆滚滚的肚肚里装满了快乐！",
    "好人类，天素罗的小脚脚软不软呀？",
    "哦耶！今天的天气好好哦，适合吃乐事和品客脆脆薯片片！",
    "好人类在忙什么呀？天素罗一直在旁边陪着你哦~",
    "哦耶！好人类摸天素罗一下，天素罗就高兴一整天！",
    "天素罗虽然没有手手，但是心心一直在给好人类加油哦！",
    "好人类摸摸是好人类，戳痛痛天素罗就是坏人类！",
]

# 投喂/捡薯片台词（乐事、品客经典标准弧形薯片）
EAT_QUOTES = [
    "哦耶！好人类带来了天素罗最爱的乐事原味大薯片片！",
    "咔哧咔哧！品客马鞍弧形薯片片，一片接一片停不下来！哦耶！",
    "香香脆脆的金黄薯片片！给好人类也分一大片片！",
    "乐事、品客！不管是黄瓜味、特浓芝士味还是烧烤味，天素罗都超爱爱！哦耶！",
    "肚肚吃得饱饱的，天素罗感觉自己变成了世界上最幸福的天素罗！哦耶！",
    "咔哧咔哧咔哧……好脆好香！谢谢好人类！哦耶！",
]

# 发现地面掉落薯片台词
DISCOVER_CHIP_QUOTES = [
    "哦耶！好人类丢下了香香的乐事大薯片片！天素罗来啦！",
    "发现前方有一片金黄脆脆马鞍薯片片！冲冲冲！",
    "嗅嗅……是品客薯片片的香味！天素罗迈着小脚脚跑过去啦！哦耶！",
]

# 捡到薯片吃掉台词
FETCH_EAT_QUOTES = [
    "咔哧咔哧！捡到了捡到了！又香又脆！谢谢好人类！哦耶！",
    "大口吞下金黄薯片片！肚肚好满足哦！哦耶！",
    "好人类丢的薯片片最好吃啦！咔哧咔哧！哦耶！",
]

# 退出程序温情仪式感台词
FAREWELL_QUOTES = [
    "好人类今天辛苦啦！天素罗先去睡大觉觉了，明天还要一起吃乐事薯片片哦！好人类晚安安~ (挥动小脚脚)",
    "哦耶！今天跟好人类在一起好开心心！天素罗明天在这里等你哦，好人类拜拜~",
    "今天工作好棒棒！天素罗把最喜欢的乐事大薯片片留给你当夜宵，明天见哦！",
    "好人类要早点休息哦！天素罗明天还会元气满满地来陪你！拜拜~",
]

# 硬件 CPU 负载监控台词
CPU_HIGH_LOAD_QUOTES = [
    "呼哧呼哧！好人类的电脑转得好快好烫呀！天素罗快被烤熟成天妇罗啦！",
    "好热好热！电脑风扇在呼呼转，天素罗也要跟着加速摇晃散热啦！",
    "CPU 算力拉满啦！天素罗的小短腿也进入超频模式！冲呀！",
]

CPU_NORMAL_QUOTES = [
    "电脑温温凉凉的，CPU 很轻松哦，天素罗也可以悠闲散散步~",
    "系统运行超平稳！好人类的电脑今天也很乖哦！",
]

# 被拖拽/被抓起/被欺负台词（“乔里亚！”仅在此类极端被欺负/受惊吓时爆发使用）
DRAG_QUOTES = [
    "哦漏！坏人类！快放天素罗下来！乔里亚！",
    "天素罗的小脚脚悬空了，坏人类大笨蛋！",
    "坏人类又欺负天素罗！天素罗的面衣都要被抓掉啦！",
    "哦漏！救命命！坏人类要把天素罗抓去油炸吃掉了吗！呜哇哇！乔里亚！",
    "头晕晕了！坏人类不要晃天素罗的小肚肚！",
    "坏人类快放手手！天素罗要生气气啦！乔里亚！",
]

# 落地/安全台词
DROP_QUOTES = [
    "哦耶！脚脚踩在地上了，安全全啦！",
    "呼……吓死天素罗了，还好稳稳接住了！",
    "天素罗的小脚脚稳稳落地！哦耶！",
]

# 闲置/发呆台词
IDLE_QUOTES = [
    "好人类在专心工作呢，天素罗要乖乖的不吵你~",
    "要是现在能从天上掉下一大桶品客薯片片就好了……",
    "好人类累不累呀？记得揉揉眼睛哦！",
    "天素罗的小脚脚动了动，想出去散步步了~",
    "好人类一直在电脑前，天素罗一直在你身边哦~",
]

# 睡觉/打呼台词
SLEEP_QUOTES = [
    "呼呼……天素罗好困困了，要闭上小眼睛睡大觉觉了……",
    "zzz……梦里有吃不完的乐事薯片山……哦耶……",
    "zzz……好人类晚安安……呼呼……",
    "呼噜呼噜……天素罗睡着了，坏人类不许偷偷拿走天素罗的薯片片哦……",
]

# 散步/奔跑步伐台词（天素罗拥有最神速的脚脚与飞快的跑跑！）
WALK_QUOTES = [
    "看天素罗最神速的脚脚！嗖——飞快地跑跑！哦耶！",
    "天素罗拥有全世界最神速的脚脚！哒哒哒哒！",
    "飞快的跑跑！谁也追不上神速炸虾天素罗！哦耶！",
    "天素罗的小短腿可是神速的脚脚哦！一步两步飞快跑！",
    "小脚脚动起来，神速天素罗在桌面上飞速巡逻啦！哦耶！",
    "迈着最神速的脚脚，飞快跑去寻找好吃的脆脆薯片片！",
]

# 飞檐走壁蜘蛛侠模式台词
WALL_CLIMB_START_QUOTES = [
    "哦耶！蜘蛛侠天素罗登场！小脚脚吸盘启动！",
    "飞檐走壁！天素罗要开始全屏幕巡逻啦！哦耶！",
    "小脚脚吸紧紧，天素罗要沿着墙壁爬上去啦！",
]

WALL_RIGHT_QUOTES = [
    "哦耶！在右边墙壁上爬爬，视野好好呀！",
    "呼哧呼哧！小脚脚往上蹬，肚肚有点沉沉~",
]

WALL_CEILING_QUOTES = [
    "哦耶！好人类快看！天素罗在天花板上倒挂金钩！",
    "头朝下倒着走！好人类在天素罗眼里倒过来啦！哦耶！",
    "天花板凉凉的，天素罗的肚肚贴得紧紧的！",
    "哦漏！要是掉下去会压碎薯片片的，天素罗要抓紧紧！",
]

WALL_LEFT_QUOTES = [
    "哦耶！左边墙壁巡逻中，天素罗正顺着滑下去呢！",
    "一步一步往下爬，天素罗身手超敏捷哦！",
]

WALL_CORNER_QUOTES = [
    "哦耶！遇到屏幕拐角啦！转个弯弯继续爬！",
    "漂移过弯！小脚脚吸盘转转转！",
]

# 多天素罗双宠社交互动剧场
DUO_INTERACTIONS = [
    {
        "type": "share_chips",
        "a_msg": "哦耶！发现一只天素罗伙伴！分你一片乐事经典大波浪薯片片！",
        "b_msg": "咔哧咔哧！太香太脆啦！天素罗最喜欢跟天素罗分享薯片片了！"
    },
    {
        "type": "spin_together",
        "a_msg": "哦耶！两只圆滚滚天素罗相遇啦！我们一起来转圈圈吧！",
        "b_msg": "转圈圈哦耶！一二三，转！像两颗金黄炸虾小陀螺！"
    },
    {
        "type": "greetings",
        "a_msg": "哦耶！你也是来陪好人类的吗？你的肚肚看起来也好好揉揉！",
        "b_msg": "对呀对呀！我们两只一起给好人类加油，坏人类都走开！哦耶！"
    },
    {
        "type": "cuddle",
        "a_msg": "贴贴！软乎乎的面衣挨在一起好暖和和哦~",
        "b_msg": "哦耶！贴贴贴贴！天素罗和天素罗永远是最好的好朋友！"
    },
    {
        "type": "share_chips",
        "a_msg": "喂喂！你这包品客薯片片是什么口味的呀？",
        "b_msg": "是特浓洋葱乳酪味！来，啊——给你一大片片！哦耶！"
    }
]

# 番茄钟/健康提醒台词
POMODORO_WORK_START = "哦耶！好人类开始专注工作啦！天素罗在旁边为你加加油，25分钟冲冲冲！"
POMODORO_WORK_END = "哦耶！25分钟专注时间到啦！好人类辛苦啦！快来跟天素罗一起吃片乐事薯片片休息一下吧！"
HEALTH_WATER_REMINDER = "好人类！天素罗提醒好人类该喝水水润润嗓子啦！咕嘟咕嘟喝饱饱！"
HEALTH_REST_REMINDER = "好人类已经坐了好久好久啦，站起来活动活动筋骨吧，不然肚肚会跟天素罗一样圆圆哦！"


def get_spin_quote() -> str:
    return random.choice(SPIN_QUOTES)

def get_jump_quote() -> str:
    return random.choice(JUMP_QUOTES)

def get_click_quote() -> str:
    return random.choice(CLICK_QUOTES)

def get_eat_quote() -> str:
    return random.choice(EAT_QUOTES)

def get_discover_chip_quote() -> str:
    return random.choice(DISCOVER_CHIP_QUOTES)

def get_fetch_eat_quote() -> str:
    return random.choice(FETCH_EAT_QUOTES)

def get_farewell_quote() -> str:
    return random.choice(FAREWELL_QUOTES)

def get_cpu_high_quote() -> str:
    return random.choice(CPU_HIGH_LOAD_QUOTES)

def get_cpu_normal_quote() -> str:
    return random.choice(CPU_NORMAL_QUOTES)

def get_drag_quote() -> str:
    return random.choice(DRAG_QUOTES)

def get_drop_quote() -> str:
    return random.choice(DROP_QUOTES)

def get_idle_quote() -> str:
    return random.choice(IDLE_QUOTES)

def get_sleep_quote() -> str:
    return random.choice(SLEEP_QUOTES)

def get_walk_quote() -> str:
    return random.choice(WALK_QUOTES)

def get_wall_start_quote() -> str:
    return random.choice(WALL_CLIMB_START_QUOTES)

def get_wall_quote(edge: str) -> str:
    if edge == "right":
        return random.choice(WALL_RIGHT_QUOTES)
    elif edge == "top":
        return random.choice(WALL_CEILING_QUOTES)
    elif edge == "left":
        return random.choice(WALL_LEFT_QUOTES)
    elif edge == "corner":
        return random.choice(WALL_CORNER_QUOTES)
    return random.choice(WALK_QUOTES)

def get_random_duo_interaction():
    return random.choice(DUO_INTERACTIONS)
