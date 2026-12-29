// SPDX-License-Identifier: MIT
// "start" uses one-based video frames. "camera" is the corresponding station in Blender.
const route = [
    {"id":"wide","camera":12,"title":"两处校园","note":"先从西南上空俯瞰。横贯东西的锦绣大道把两处校园串在一起。","zone":"all","point":"map","start":1,"count":120},
    {"id":"south","camera":15,"title":"一期南门","note":"贴近路面看竖向校名，穿过门楼便是一期中轴。","zone":"west","point":"south","start":121,"count":75},
    {"id":"phase1","camera":13,"title":"一期中轴","note":"抬高视线，宿舍、教学楼和广场顺着主路展开。","zone":"west","point":"sq","start":196,"count":75},
    {"id":"doves","camera":26,"title":"广场上的鸽子","note":"镜头落到广场地面。鸽子低头觅食，颈羽随动作露出青紫色。","zone":"west","point":"sq","start":271,"count":75},
    {"id":"takeoff","camera":27,"title":"离地","note":"顺着鸽群起飞的方向，看教学楼之间的天空。","zone":"west","point":"sq","start":346,"count":60},
    {"id":"bridge","camera":17,"title":"善思楼连廊","note":"从树下仰望 1 栋和 3 栋之间的架空连廊。","zone":"west","point":"bridge","start":406,"count":90},
    {"id":"squirrel","camera":31,"title":"树下的松鼠","note":"一颗橡实藏在爪子里，另一颗落在草叶间。","zone":"west","point":"sq","start":496,"count":75},
    {"id":"phase23","camera":14,"title":"二、三期校区","note":"从锦绣大道 99 号上方俯瞰水庭、教学区和运动场。","zone":"east","point":"north","start":571,"count":75},
    {"id":"north","camera":18,"title":"北二门","note":"门廊、主路和长草坪把视线引向 35 栋。","zone":"east","point":"north","start":646,"count":75},
    {"id":"avenue","camera":23,"title":"林荫道","note":"行人从树影间走来。留意脚边的树池、花境与路缘。","zone":"east","point":"avenue","start":721,"count":75},
    {"id":"wings","camera":33,"title":"花间","note":"降低视点，观察蝶翼的纹样、细触角和花瓣。","zone":"east","point":"avenue","start":796,"count":75},
    {"id":"tower","camera":19,"title":"35 栋教学楼","note":"沿中轴望向主楼，深色方格立面框住中央开口。","zone":"east","point":"tower","start":871,"count":75},
    {"id":"track","camera":22,"title":"体育馆与田径场","note":"从跑道弯道上方看 29 栋。白色场地线沿着草坪向看台延伸。","zone":"east","point":"track","start":946,"count":75},
    {"id":"activity","camera":21,"title":"大学生活动中心","note":"59 栋的玻璃门厅与立体字从树梢后显露。","zone":"east","point":"activity","start":1021,"count":75},
    {"id":"library","camera":20,"title":"图书馆水庭","note":"向 31 栋临水的一面靠近，观察浅色窗框和伸向水面的栈桥。","zone":"east","point":"library","start":1096,"count":90},
    {"id":"swallows","camera":30,"title":"燕过水庭","note":"沿水面跟随燕子掠过岸线，辨认收拢的长翼和分叉的尾羽。","zone":"east","point":"library","start":1186,"count":75},
    {"id":"pair","camera":29,"title":"黑天鹅","note":"两只黑天鹅游过湖面。水纹在它们身后散开。","zone":"east","point":"lake","start":1261,"count":98},
    {"id":"bike","camera":24,"title":"沿湖骑行","note":"跟随单车经过人行横道，左侧就是游泳馆。","zone":"east","point":"bike","start":1359,"count":82},
    {"id":"aerial","camera":4,"title":"游泳馆","note":"从北侧看 52 栋的双跨屋面、偏置门廊与连续高窗。","zone":"hall","point":"hall","start":1441,"count":75},
    {"id":"entry","camera":1,"title":"雨棚下","note":"沿七级台阶望向凹廊，蓝色馆名架在玻璃雨棚前缘。","zone":"hall","point":"hall","start":1516,"count":83},
    {"id":"pool","camera":7,"title":"泳池与波浪顶","note":"沿泳道看向另一端。隐藏 52.7 集合可检查空池的标线。","zone":"hall","point":"hall","start":1599,"count":105},
    {"id":"landing","camera":11,"title":"门廊一角","note":"白色盆栽之间，门前的黑猫坐在台阶上。","zone":"hall","point":"hall","start":1704,"count":52},
    {"id":"cat","camera":9,"title":"小黑猫","note":"靠近一点，可以看见眼睛里的倒影和翘起的尾尖。","zone":"hall","point":"hall","start":1756,"count":83},
    {"id":"last","camera":34,"title":"暮色","note":"回望二、三期的水面与屋顶。暖光来自分镜中的日照设置。","zone":"east","point":"map","start":1839,"count":82}
];
