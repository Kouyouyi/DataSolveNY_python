#include "mainwindow.h"
#include "ui_mainwindow.h"
#include <QSettings>
#include <QFileDialog>
#include <QMessageBox>
#include <QtXlsx/QtXlsx>
#include <QDebug>

#include "DataSolveLib.h"
#include <windows.h>

#include "jsontoptxdll.h"

//C#接口，邢台先锋提供的转JSON工具
extern "C" __declspec(dllimport)  bool MY_convert(char* file_path);





//strWorkPath 算法dll文件夹路径绝对路径
//strTpb tpb文件径绝对路径
int ptb_extern_xlsx(QString strWorkPath,QString strTpb)
{
    AlgInit(strWorkPath.toLocal8Bit().data(), strWorkPath.toLocal8Bit().size());
    char version[100];
    GetAlgVersion(version);
    File4Nodejs pInfo = {};
    int32_t ret = SetFile(strTpb.toLocal8Bit().data(), strTpb.toLocal8Bit().size(), &pInfo);
    if(ret != 1)
    {
        return ret;//文件异常返回
    }

    double swalk = 0.0;
    double ewalk = 0.0;
    GetWalk(&swalk, &ewalk);

    int beginSolveIndex = 0;
    FileSolveInfo PrevCycleFiles ;
    int PrevCycleCount = 0;
    BeginAnalyse(beginSolveIndex,&PrevCycleFiles,PrevCycleCount);

    uint8_t isFinish = 0;
    uint32_t currentUseL = 0;
    uint32_t currentCount = 0;
    uint32_t woundCount = 0;
    while (isFinish == 0)
    {
        GetAnalyseProcess(&currentUseL, &currentCount, &woundCount, &isFinish);
        QApplication::processEvents();
        Sleep(100);
    }

    FileSolveInfo info;
    GetSolveInfoItemCount(&info);

    //为Blocks Marks Wounds Backs分配内存
    info.Blocks = (BLOCK_B4Nodejs*)malloc(sizeof(BLOCK_B4Nodejs)*info.BlockCount);
    info.Marks = (Position_Mark_RAW*)malloc(sizeof(Position_Mark_RAW)*info.MarkCount);
    info.Wounds = (Wound4Nodejs*)malloc(sizeof(Wound4Nodejs)*info.WoundCount);
    info.Backs = (BackAction*)malloc(sizeof(BackAction)*info.BackCount);
    info.QualityInfo.ManualMarKs = (Position_Mark_RAW*)malloc(sizeof(Position_Mark_RAW)*info.QualityInfo.ManualMarkCount);
    info.QualityInfo.LoseCouples = (LoseCouple*)malloc(sizeof(LoseCouple)*info.QualityInfo.LoseCoupleCount);
    info.QualityInfo.ErroeRects = (ErroeRect*)malloc(sizeof(ErroeRect)*info.QualityInfo.ErroeRectCount);
    info.QualityInfo.LoseDetects = (LoseDetect*)malloc(sizeof(LoseDetect)*info.QualityInfo.LoseDetectCount);

    GetSolveInfo(&info);

    BLOCK_B4Nodejs block = {};
    if(info.BlockCount > 1)
    {
        block = info.Blocks[0];
    }

    //根据伤损信息，输出excel
    QXlsx::Document xlsx;
    xlsx.addSheet("基础信息");
    xlsx.addSheet("伤损列表");
    xlsx.addSheet("伤损统计");
    xlsx.selectSheet("基础信息");
    //首先基础信息
    //作业文件名
    QString work_file_name = QString::fromLocal8Bit(pInfo.FileName);
    xlsx.write("A1","作业文件名");
    xlsx.write("B1",work_file_name.left(30));
    //算法版本
    QString str_version(version);
    xlsx.write("A2","算法版本");
    xlsx.write("B2",str_version);
    //线名/站名
    QString str_linename;
    if(pInfo.xianbie == 1)//正线
    {
        str_linename = QString("%1").arg(pInfo.PlyNo,4,10,QLatin1Char('0'));
    }
    else
    {
        str_linename = QString("%1").arg(pInfo.StationNum,4,10,QLatin1Char('0'));
    }
    xlsx.write("A3","线名/站名");
    xlsx.write("B3",str_linename);
    //作业方向
    QString str_direction;
    if(pInfo.direction)
    {
        str_direction = "顺里程";
    }
    else
    {
        str_direction = "逆里程";
    }
    xlsx.write("A4","作业方向");
    xlsx.write("B4",str_direction);
    //股别
    QString str_leftright;
    if(pInfo.leftright)
    {
        str_leftright = "左";
    }
    else
    {
        str_leftright = "右";
    }
    xlsx.write("A5","股别");
    xlsx.write("B5",str_leftright);
    //行别
    QString str_xingbie;
    if(pInfo.xingbie == 0)
    {
        str_xingbie = "单线";
    }
    else if(pInfo.xingbie == 1)
    {
        str_xingbie = "上行";
    }
    else
    {
        str_xingbie = "下行";
    }
    xlsx.write("A6","行别");
    xlsx.write("B6",str_xingbie);
    //线别
    QString str_xianbie;
    if(pInfo.xianbie == 0)
    {
        str_xianbie = "站线";
    }
    else if(pInfo.xianbie == 1)
    {
        str_xianbie = "正线";
    }
    else if(pInfo.xianbie == 2)
    {
        str_xianbie = "联线";
    }
    else
    {
        str_xianbie = "其他";
    }
    xlsx.write("A7","线别");
    xlsx.write("B7",str_xianbie);

    //日期
    QString str_date(pInfo.s_time);
    xlsx.write("A8","日期");
    xlsx.write("B8",str_date);

    //作业里程
    QString str_work_mile;
    str_work_mile = QString :: number(swalk,'f',3) + "km-" + QString :: number(ewalk,'f',6)+"km";
    xlsx.write("A9","作业里程");
    xlsx.write("B9",str_work_mile);

    //作业总量
    QString str_total_mile;
    str_total_mile = QString :: number(fabs(ewalk - swalk),'f',3);
    xlsx.write("A10","作业总量(km)");
    xlsx.write("B10",str_total_mile);

    //车型
    QString str_carType;
    if(pInfo.carType)
    {
        str_carType = "右手车";
    }
    else
    {
        str_carType = "左手车";
    }
    xlsx.write("A11","车型");
    xlsx.write("B11",str_carType);

    //工务段名称
    QString str_gwd = QString("%1").arg(pInfo.gwd,4,10,QLatin1Char('0'));
    xlsx.write("A12","工务段名称");
    xlsx.write("B12",str_gwd);

    //工区
    QString str_section = QString("%1").arg(pInfo.section,4,10,QLatin1Char('0'));
    xlsx.write("A13","工区");
    xlsx.write("B13",str_section);

    //班组
    QString str_group = QString("%1").arg(pInfo.group,4,10,QLatin1Char('0'));
    xlsx.write("A14","班组");
    xlsx.write("B14",str_group);

    //工号
    QString str_user = QString("%1").arg(block.blockHead.user,4,10,QLatin1Char('0'));
    xlsx.write("A15","工号");
    xlsx.write("B15",str_user);

    //A(dB)
    QString str_A = QString :: number(block.blockHead.gain[ACH_A]*0.5,'f',1);
    xlsx.write("A16","A(dB)");
    xlsx.write("B16",str_A);

    //a(dB)
    QString str_a = QString :: number(block.blockHead.gain[ACH_a]*0.5,'f',1);
    xlsx.write("A17","a(dB)");
    xlsx.write("B17",str_a);

    //B(dB)
    QString str_B = QString :: number(block.blockHead.gain[ACH_B]*0.5,'f',1);
    xlsx.write("A18","B(dB)");
    xlsx.write("B18",str_B);

    //b(dB)
    QString str_b = QString :: number(block.blockHead.gain[ACH_b]*0.5,'f',1);
    xlsx.write("A19","b(dB)");
    xlsx.write("B19",str_b);

    //C(dB)
    QString str_C = QString :: number(block.blockHead.gain[ACH_C]*0.5,'f',1);
    xlsx.write("A20","C(dB)");
    xlsx.write("B20",str_C);

    //c(dB)
    QString str_c = QString :: number(block.blockHead.gain[ACH_c]*0.5,'f',1);
    xlsx.write("A21","c(dB)");
    xlsx.write("B21",str_c);

    //D(dB)
    QString str_D = QString :: number(block.blockHead.gain[ACH_D]*0.5,'f',1);
    xlsx.write("A22","D(dB)");
    xlsx.write("B22",str_D);

    //E(dB)
    QString str_E = QString :: number(block.blockHead.gain[ACH_E]*0.5,'f',1);
    xlsx.write("A23","E(dB)");
    xlsx.write("B23",str_E);

    //F(dB)
    QString str_F = QString :: number(block.blockHead.gain[ACH_F]*0.5,'f',1);
    xlsx.write("A24","F(dB)");
    xlsx.write("B24",str_F);

    //G(dB)
    QString str_G = QString :: number(block.blockHead.gain[ACH_G]*0.5,'f',1);
    xlsx.write("A25","G(dB)");
    xlsx.write("B25",str_G);

    //获取伤损列表
    //qDebug() << "获取伤损列表";
    xlsx.selectSheet("伤损列表");
    xlsx.write("A1","序号");
    xlsx.write("B1","里程");
    xlsx.write("C1","伤损位置");
    xlsx.write("D1","伤损类型");
    xlsx.write("E1","伤损程度");

    //伤损统计
    int num_CAPABLIE = 0;//疑似伤损个数
    int num_WD_LESS = 0;//不到轻伤个数
    int num_SMALL = 0;//轻伤个数
    int num_MEDIUM = 0;//轻发个数
    int num_SERIOUS = 0;//重伤个数
    int num_BREAK = 0;//折断个数

    int num_W_NORMAL = 0;//非伤
    int num_W_HS = 0;//核伤
    int num_W_YLS	= 0;//鱼鳞伤
    int num_W_HORIZONAL_CRACK = 0;//水平裂纹
    int num_W_JOINT = 0;//接头伤损
    int num_W_SEWLR = 0;//铝热焊缝伤损
    int num_W_SEWCH = 0;//厂焊伤损
    int num_W_SEWXCH = 0;//现场焊伤损（暂时先归类到铝热焊伤损）
    int num_W_SCREW_CRACK1 = 0;
    int num_W_SCREW_CRACK2 = 0;
    int num_W_SCREW_CRACK3 = 0;
    int num_W_SCREW_CRACK4 = 0;
    int num_W_SCREW_HORIZON_CRACK_RIGHT = 0;//螺孔右侧水平裂纹
    int num_W_SCREW_HORIZON_CRACK_LEFT = 0;//螺孔左侧水平裂纹
    int num_W_GUIDE_CRACK1 = 0;
    int num_W_GUIDE_CRACK2 = 0;
    int num_W_GUIDE_CRACK3 = 0;
    int num_W_GUIDE_CRACK4 = 0;
    int num_W_GUIDE_HORIZON_CRACK_RIGHT = 0;//导孔右侧水平裂纹
    int num_W_GUIDE_HORIZON_CRACK_LEFT = 0;//导孔左侧水平裂纹
    int num_W_VERTICAL_CRACK = 0;//纵向水平裂纹
    int num_W_SKEW_CRACK = 0;// 斜裂纹
    int num_W_BOTTOM_TRANSVERSE_CRACK = 0;//轨底横向裂纹（半圆形，竖直截面内）
    int num_W_HEAD_EX = 0;//轨头异常
    int num_W_JAW_EX = 0;//轨颚异常
    int num_W_WAIST_EX = 0;//轨腰异常
    int num_W_BOTTOM_EX = 0;//轨底异常
    int num_W_DOUBLEHOULE_SCREW = 0;//螺孔套孔
    int num_W_DOUBLEHOULE_GUIDE = 0;//导孔套孔
    int num_W_DOUBLE_HOLE = 0;//多孔
    int num_W_MANUAL = 0;//人工标记伤损

    for(int i = 0; i < info.WoundCount;i++)
    {
        Wound4Nodejs wound  = info.Wounds[i];
        //序号	里程	伤损位置	伤损类型	伤损程度
        QString str_wound_number = QString::number(i+1);
        QString str_wound_mile = QString::number(wound.Walk2,'f',6);
        QString str_wound_place = "未知";
        switch (wound.Place)
        {
        case WP_UNKNOWN : str_wound_place = "未知"; break;
        case WP_TM : str_wound_place = "轨头踏面中";break;
        case WP_HEAD_IN : str_wound_place = "轨头内侧";break;
        case WP_HEAD_MID : str_wound_place = "轨头中侧";	break;
        case WP_HEAD_OUT : str_wound_place = "轨头外侧";break;
        case WP_HEAD : str_wound_place = "轨头";break;
        case WP_ANGLE : str_wound_place = "轨距角";break;
        case WP_JAW_IN : str_wound_place = "轨颚内侧";break;
        case WP_JAW_OUT : str_wound_place = "轨颚外侧";break;
        case WP_WAIST : str_wound_place = "轨腰";break;
        case WP_BOTTOM : str_wound_place = "轨底";break;
        case WP_BOTTOM_ANGLE_IN : str_wound_place = "轨底";break;
        case WP_BOTTOM_ANGLE_OUT : str_wound_place = "轨底";break;
        default:str_wound_place = "未知";
        }

        QString str_wound_type = "非伤";
        switch (wound.Type)
        {
        case W_NORMAL : str_wound_type = "非伤"; num_W_NORMAL++;break;
        case W_HS :	str_wound_type = "核伤";num_W_HS++;break;
        case W_YLS : str_wound_type = "鱼鳞伤";num_W_YLS++;break;
        case W_HORIZONAL_CRACK :str_wound_type = "水平裂纹";num_W_HORIZONAL_CRACK++;break;
        case W_JOINT : str_wound_type = "接头伤损";num_W_JOINT++;break;
        case W_SEWLR : str_wound_type = "铝热焊缝伤损";num_W_SEWLR++;break;
        case W_SEWCH : str_wound_type = "厂焊伤损";num_W_SEWCH++;break;
        case W_SEWXCH :	str_wound_type = "现场焊伤损";num_W_SEWXCH++;break;
        case W_SCREW_CRACK1 : str_wound_type = "螺孔一象限裂纹";num_W_SCREW_CRACK1++;break;
        case W_SCREW_CRACK2 : str_wound_type = "螺孔二象限裂纹";num_W_SCREW_CRACK2++;break;
        case W_SCREW_CRACK3 : str_wound_type = "螺孔三象限裂纹";num_W_SCREW_CRACK3++;break;
        case W_SCREW_CRACK4 : str_wound_type = "螺孔四象限裂纹";num_W_SCREW_CRACK4++;break;
        case W_SCREW_HORIZON_CRACK_RIGHT : str_wound_type = "螺孔右侧水平裂纹";num_W_SCREW_HORIZON_CRACK_RIGHT++;break;
        case W_SCREW_HORIZON_CRACK_LEFT : str_wound_type = "螺孔左侧水平裂纹";num_W_SCREW_HORIZON_CRACK_LEFT++;break;
        case W_GUIDE_CRACK1 : str_wound_type = "导孔一象限裂纹";num_W_GUIDE_CRACK1++;break;
        case W_GUIDE_CRACK2 : str_wound_type = "导孔二象限裂纹";num_W_GUIDE_CRACK2++;break;
        case W_GUIDE_CRACK3 : str_wound_type = "导孔三象限裂纹";num_W_GUIDE_CRACK3++;break;
        case W_GUIDE_CRACK4 : str_wound_type = "导孔四象限裂纹";num_W_GUIDE_CRACK4++;break;
        case W_GUIDE_HORIZON_CRACK_RIGHT : str_wound_type = "导孔右侧水平裂纹";num_W_GUIDE_HORIZON_CRACK_RIGHT++;break;
        case W_GUIDE_HORIZON_CRACK_LEFT : str_wound_type = "导孔左侧水平裂纹";num_W_GUIDE_HORIZON_CRACK_LEFT++;break;
        case W_VERTICAL_CRACK :	str_wound_type = "纵向水平裂纹";num_W_VERTICAL_CRACK++;break;
        case W_SKEW_CRACK : str_wound_type = "斜裂纹";num_W_SKEW_CRACK++;break;
        case W_BOTTOM_TRANSVERSE_CRACK : str_wound_type = "轨底横向裂纹";num_W_BOTTOM_TRANSVERSE_CRACK++;break;
        case W_HEAD_EX :str_wound_type = "轨头异常";num_W_HEAD_EX++;break;
        case W_JAW_EX :str_wound_type = "轨颚异常";num_W_JAW_EX++;break;
        case W_WAIST_EX :	str_wound_type = "轨腰异常";num_W_WAIST_EX++;break;
        case W_BOTTOM_EX :	str_wound_type = "轨底异常";num_W_BOTTOM_EX++;break;
        case W_DOUBLEHOULE_SCREW : str_wound_type = "螺孔套孔";num_W_DOUBLEHOULE_SCREW++;break;
        case W_DOUBLEHOULE_GUIDE :	str_wound_type = "导孔套孔";num_W_DOUBLEHOULE_GUIDE++;break;
        case W_DOUBLE_HOLE : str_wound_type = "多孔";num_W_DOUBLE_HOLE++;break;
        case W_MANUAL : str_wound_type = "人工标记伤损";num_W_MANUAL++;break;
        default:str_wound_type = "非伤";
        }

        QString str_wound_degree = "正常";
        switch (wound.Degree)
        {
        case WD_CAPABLIE : str_wound_degree = "疑似"; num_CAPABLIE++;break;
        case WD_LESS : str_wound_degree = "不到轻伤";num_WD_LESS++;break;
        case WD_SMALL : str_wound_degree = "轻伤";num_SMALL++;break;
        case WD_MEDIUM : str_wound_degree = "轻发";num_MEDIUM++;break;
        case WD_SERIOUS : str_wound_degree = "重伤";num_SERIOUS++;break;
        case WD_BREAK : str_wound_degree = "折断";num_BREAK++;break;
        case WD_NORMAL : str_wound_degree = "正常";break;
        default:str_wound_degree = "正常";
        }

        xlsx.write("A"+QString::number(i+2),str_wound_number);
        xlsx.write("B"+QString::number(i+2),str_wound_mile);
        xlsx.write("C"+QString::number(i+2),str_wound_place);
        xlsx.write("D"+QString::number(i+2),str_wound_type);
        xlsx.write("E"+QString::number(i+2),str_wound_degree);
    }

    //伤损统计sheet
    xlsx.selectSheet("伤损统计");
    xlsx.write("A1","疑似");xlsx.write("B1",QString::number(num_CAPABLIE));
    xlsx.write("A2","不到轻伤");xlsx.write("B2",QString::number(num_WD_LESS));
    xlsx.write("A3","轻伤");xlsx.write("B3",QString::number(num_SMALL));
    xlsx.write("A4","轻发");xlsx.write("B4",QString::number(num_MEDIUM));
    xlsx.write("A5","重伤");xlsx.write("B5",QString::number(num_SERIOUS));
    xlsx.write("A6","折断");xlsx.write("B6",QString::number(num_BREAK));

    xlsx.write("A9","非伤");xlsx.write("B9",QString::number(num_W_NORMAL));
    xlsx.write("A10","核伤");xlsx.write("B10",QString::number(num_W_HS));
    xlsx.write("A11","鱼鳞伤");xlsx.write("B11",QString::number(num_W_YLS));
    xlsx.write("A12","水平裂纹");xlsx.write("B12",QString::number(num_W_HORIZONAL_CRACK));
    xlsx.write("A13","接头伤损");xlsx.write("B13",QString::number(num_W_JOINT));
    xlsx.write("A14","铝热焊缝伤损");xlsx.write("B14",QString::number(num_W_SEWLR));
    xlsx.write("A15","厂焊伤损");xlsx.write("B15",QString::number(num_W_SEWCH));
    xlsx.write("A16","现场焊伤损");xlsx.write("B16",QString::number(num_W_SEWXCH));
    xlsx.write("A17","螺孔一象限裂纹");xlsx.write("B17",QString::number(num_W_SCREW_CRACK1));
    xlsx.write("A18","螺孔二象限裂纹");xlsx.write("B18",QString::number(num_W_SCREW_CRACK2));
    xlsx.write("A19","螺孔三象限裂纹");xlsx.write("B19",QString::number(num_W_SCREW_CRACK3));
    xlsx.write("A20","螺孔四象限裂纹");xlsx.write("B20",QString::number(num_W_SCREW_CRACK4));
    xlsx.write("A21","螺孔右侧水平裂纹");xlsx.write("B21",QString::number(num_W_SCREW_HORIZON_CRACK_RIGHT));
    xlsx.write("A22","螺孔左侧水平裂纹");xlsx.write("B22",QString::number(num_W_SCREW_HORIZON_CRACK_LEFT));
    xlsx.write("A23","导孔一象限裂纹");xlsx.write("B23",QString::number(num_W_GUIDE_CRACK1));
    xlsx.write("A24","导孔二象限裂纹");xlsx.write("B24",QString::number(num_W_GUIDE_CRACK2));
    xlsx.write("A25","导孔三象限裂纹");xlsx.write("B25",QString::number(num_W_GUIDE_CRACK3));
    xlsx.write("A26","导孔四象限裂纹");xlsx.write("B26",QString::number(num_W_GUIDE_CRACK4));
    xlsx.write("A27","导孔右侧水平裂纹");xlsx.write("B27",QString::number(num_W_GUIDE_HORIZON_CRACK_RIGHT));
    xlsx.write("A28","导孔左侧水平裂纹");xlsx.write("B28",QString::number(num_W_GUIDE_HORIZON_CRACK_LEFT));
    xlsx.write("A29","纵向水平裂纹");xlsx.write("B29",QString::number(num_W_VERTICAL_CRACK));
    xlsx.write("A30","斜裂纹");xlsx.write("B30",QString::number(num_W_SKEW_CRACK));
    xlsx.write("A31","轨底横向裂纹");xlsx.write("B31",QString::number(num_W_BOTTOM_TRANSVERSE_CRACK));
    xlsx.write("A32","轨头异常");xlsx.write("B32",QString::number(num_W_HEAD_EX));
    xlsx.write("A33","轨颚异常");xlsx.write("B33",QString::number(num_W_JAW_EX));
    xlsx.write("A34","轨腰异常");xlsx.write("B34",QString::number(num_W_WAIST_EX));
    xlsx.write("A35","轨底异常");xlsx.write("B35",QString::number(num_W_BOTTOM_EX));
    xlsx.write("A36","螺孔套孔");xlsx.write("B36",QString::number(num_W_DOUBLEHOULE_SCREW));
    xlsx.write("A37","导孔套孔");xlsx.write("B37",QString::number(num_W_DOUBLEHOULE_GUIDE));
    xlsx.write("A38","多孔");xlsx.write("B38",QString::number(num_W_DOUBLE_HOLE));
    xlsx.write("A39","人工标伤");xlsx.write("B39",QString::number(num_W_MANUAL));

    //xlsx文件保存
    QString xlsx_filename;
    QStringList list =  strTpb.split('.');
    for(int j = 0; j < list.size()-1; j++)
    {
        if(j > 0)
        {
            xlsx_filename = xlsx_filename + ".";
        }
        xlsx_filename = xlsx_filename + list.at(j);
    }
    xlsx_filename = xlsx_filename + ".xlsx";
    qDebug() << xlsx_filename;
    xlsx.saveAs(xlsx_filename);
    StopAnalyse();
    ShutDown();

    free (info.Blocks );
    free(info.Marks);
    free(info.Wounds);
    free(info.Backs);
    free (info.QualityInfo.ManualMarKs );
    free(info.QualityInfo.LoseCouples);
    free(info.QualityInfo.ErroeRects);
    free(info.QualityInfo.LoseDetects);
    return 0;
}


MainWindow::MainWindow(QWidget *parent)
    : QMainWindow(parent)
    , ui(new Ui::MainWindow)
{
    ui->setupUi(this);
    this->setWindowTitle("批量数据分析工具V1.0");
    m_GcbfilePaths.clear();
    m_XxcfilePaths.clear();
    m_JsonfilePaths.clear();
    m_TpbfilePaths.clear();
    m_XlsxfilePaths.clear();
}

MainWindow::~MainWindow()
{
    delete ui;
}

void MainWindow::getGcbFileInfo(QDir &folder)
{
    if (folder.isRelative()) //如果是相对路径，转化成绝对路径
    {
        folder.makeAbsolute();
    }
    if (!folder.exists()) //判断路径是否存在
    {
        return;
    }
    // 刷新目录内容
    folder.refresh();
    // 过滤目录，只保留文件夹和文件
    folder.setFilter(QDir::Dirs | QDir::Files | QDir::NoSymLinks | QDir::NoDotAndDotDot);
    // 文件夹排在前面,按时间排序,如果需要反序QDir::Reversed
    folder.setSorting(QDir::DirsFirst | QDir::Time);
    // 列出过滤后的所有文件和文件夹
    QFileInfoList file_list = folder.entryInfoList();
    for (const auto& file_info : file_list)
    {
        if (file_info.isDir())
        {
            QDir subFolder(file_info.filePath());
            getGcbFileInfo(subFolder);
        }
        else if (file_info.isFile() && file_info.fileName().contains(".gcb"))
        {
            m_GcbfilePaths.emplace_back(file_info.filePath());//路径+文件名
        }
    }
}

void MainWindow::getXxcFileInfo(QDir &folder)
{
    if (folder.isRelative()) //如果是相对路径，转化成绝对路径
    {
        folder.makeAbsolute();
    }
    if (!folder.exists()) //判断路径是否存在
    {
        return;
    }
    // 刷新目录内容
    folder.refresh();
    // 过滤目录，只保留文件夹和文件
    folder.setFilter(QDir::Dirs | QDir::Files | QDir::NoSymLinks | QDir::NoDotAndDotDot);
    // 文件夹排在前面,按时间排序,如果需要反序QDir::Reversed
    folder.setSorting(QDir::DirsFirst | QDir::Time);
    // 列出过滤后的所有文件和文件夹
    QFileInfoList file_list = folder.entryInfoList();
    for (const auto& file_info : file_list)
    {
        if (file_info.isDir())
        {
            QDir subFolder(file_info.filePath());
            getXxcFileInfo(subFolder);
        }
        else if (file_info.isFile() && (file_info.fileName().contains(".xxc") || file_info.fileName().contains(".xxb")))
        {
            m_XxcfilePaths.emplace_back(file_info.filePath());//路径+文件名
        }
    }
}

void MainWindow::getJsonFileInfo(QDir &folder)
{
    if (folder.isRelative()) //如果是相对路径，转化成绝对路径
    {
        folder.makeAbsolute();
    }
    if (!folder.exists()) //判断路径是否存在
    {
        return;
    }
    // 刷新目录内容
    folder.refresh();
    // 过滤目录，只保留文件夹和文件
    folder.setFilter(QDir::Dirs | QDir::Files | QDir::NoSymLinks | QDir::NoDotAndDotDot);
    // 文件夹排在前面,按时间排序,如果需要反序QDir::Reversed
    folder.setSorting(QDir::DirsFirst | QDir::Time);
    // 列出过滤后的所有文件和文件夹
    QFileInfoList file_list = folder.entryInfoList();
    for (const auto& file_info : file_list)
    {
        if (file_info.isDir())
        {
            QDir subFolder(file_info.filePath());
            getJsonFileInfo(subFolder);
        }
        else if (file_info.isFile() && file_info.fileName().contains(".json"))
        {
            m_JsonfilePaths.emplace_back(file_info.filePath());//路径+文件名
        }
    }
}

void MainWindow::getTpbFileInfo(QDir& folder)
{
    if (folder.isRelative()) //如果是相对路径，转化成绝对路径
    {
        folder.makeAbsolute();
    }
    if (!folder.exists()) //判断路径是否存在
    {
        return;
    }
    // 刷新目录内容
    folder.refresh();
    // 过滤目录，只保留文件夹和文件
    folder.setFilter(QDir::Dirs | QDir::Files | QDir::NoSymLinks | QDir::NoDotAndDotDot);
    // 文件夹排在前面,按时间排序,如果需要反序QDir::Reversed
    folder.setSorting(QDir::DirsFirst | QDir::Time);
    // 列出过滤后的所有文件和文件夹
    QFileInfoList file_list = folder.entryInfoList();
    for (const auto& file_info : file_list)
    {
        if (file_info.isDir())
        {
            QDir subFolder(file_info.filePath());
            getTpbFileInfo(subFolder);
        }
        else if (file_info.isFile() && (file_info.fileName().contains(".ptB")||file_info.fileName().contains(".tpB")))
        {
            m_TpbfilePaths.emplace_back(file_info.filePath());//路径+文件名
        }
    }
}

void MainWindow::getXlsxFileInfo(QDir &folder)
{
    if (folder.isRelative()) //如果是相对路径，转化成绝对路径
    {
        folder.makeAbsolute();
    }
    if (!folder.exists()) //判断路径是否存在
    {
        return;
    }
    // 刷新目录内容
    folder.refresh();
    // 过滤目录，只保留文件夹和文件
    folder.setFilter(QDir::Dirs | QDir::Files | QDir::NoSymLinks | QDir::NoDotAndDotDot);
    // 文件夹排在前面,按时间排序,如果需要反序QDir::Reversed
    folder.setSorting(QDir::DirsFirst | QDir::Time);
    // 列出过滤后的所有文件和文件夹
    QFileInfoList file_list = folder.entryInfoList();
    for (const auto& file_info : file_list)
    {
        if (file_info.isDir())
        {
            QDir subFolder(file_info.filePath());
            getXlsxFileInfo(subFolder);
        }
        else if (file_info.isFile() && file_info.fileName().contains(".xlsx"))
        {
            m_XlsxfilePaths.emplace_back(file_info.filePath());//路径+文件名
        }
    }
}

void MainWindow::on_pushButton_ChooseDir_clicked()
{
    //选择文件夹
    QSettings setting("./cfg.ini", QSettings::IniFormat);
    QString lastPath = setting.value("LastPath").toString();

    folder_path = QFileDialog::getExistingDirectory(
                this, tr("Open Directory"), lastPath,
                QFileDialog::ShowDirsOnly | QFileDialog::DontResolveSymlinks);
    if (!folder_path.isEmpty())
    {
        setting.setValue("LastPath",folder_path);
        ui->textBrowser->append("文件夹："+folder_path);
        ui->lineEdit_DirPath->setText(folder_path);
        ui->pushButton_Process->setEnabled(true);
    }
    m_GcbfilePaths.clear();
    m_XxcfilePaths.clear();
    m_JsonfilePaths.clear();
    m_TpbfilePaths.clear();
    m_XlsxfilePaths.clear();
}

void MainWindow::on_pushButton_Process_clicked()
{
    QDir current_dir(folder_path);
    ui->pushButton_ChooseDir->setEnabled(false);
    ui->pushButton_Process->setEnabled(false);
    ui->progressBar->setEnabled(true);
    ui->progressBar->setValue(0);
    QApplication::processEvents();

    if(ui->checkBox_xcc->isChecked())
    {
        //第一步，遍历文件夹下的所有.gcb，修改为.xxc
        ui->textBrowser->append("第一步，遍历文件夹下的所有.gcb，修改为.xxc");
        getGcbFileInfo(current_dir);
        for(int i = 0; i < (int)m_GcbfilePaths.size(); i++)
        {
            ui->progressBar->setValue(20.0 * i/m_GcbfilePaths.size());
            QApplication::processEvents();
            QString gcb_file = m_GcbfilePaths.at(i);
            QStringList list =  gcb_file.split('.');
            QString xxc_filename;
            for(int j = 0; j < list.size()-1; j++)
            {
                if(j>0)
                {
                    xxc_filename = xxc_filename +".";
                }
                xxc_filename = xxc_filename +list.at(j);
            }
            xxc_filename = xxc_filename + ".xxc";
            ui->textBrowser->append(gcb_file);
            QFile file(gcb_file);
            if(file.rename(xxc_filename))
            {
                ui->textBrowser->append("文件"+gcb_file+"重命名完成");
            }
            else
            {
                ui->textBrowser->append("文件"+gcb_file+"重命名异常");
            }
        }
    }

    ui->progressBar->setValue(20);
    QApplication::processEvents();

    if(ui->checkBox_json->isChecked())
    {
        //第二步，遍历文件夹下的所有.xxc，转化为.json
        ui->textBrowser->append("第二步，遍历文件夹下的所有.xxc，转化为.json");
        getXxcFileInfo(current_dir);

        for(int i = 0; i < (int)m_XxcfilePaths.size(); i++)
        {
            ui->progressBar->setValue(20 + 20.0 * i /m_XxcfilePaths.size());
            QApplication::processEvents();

            QString xxc_file = m_XxcfilePaths.at(i);
            ui->textBrowser->append(xxc_file);

            //调用xxc转Json
            bool ret = MY_convert(xxc_file.toLocal8Bit().data());
            if(ret)
            {
                ui->textBrowser->append("文件" + xxc_file + "转化JSON完成");
            }
            else
            {
                ui->textBrowser->append("文件" + xxc_file + "转化JSON异常");
            }
            Sleep(200);
        }
    }

    ui->progressBar->setValue(40);
    QApplication::processEvents();

    if(ui->checkBox_ptb->isChecked())
    {
        //第三步，将所有.json文件转化为ptA、ptB文件
        ui->textBrowser->append("第三步，将所有.json文件转化为ptA、ptB文件");
        getJsonFileInfo(current_dir);
        for (int i = 0; i < (int)m_JsonfilePaths.size();i++ )
        {
            auto& json_file  =  m_JsonfilePaths.at(i);
            ui->textBrowser->append("转化文件"+json_file);
            ui->progressBar->setValue(40 + 20.0 * i/m_JsonfilePaths.size());
            QApplication::processEvents();

            int ret = JsonToPtxDllApp(json_file.toLocal8Bit().toStdString().c_str());
            if(ret == 0)
            {
                ui->textBrowser->append("文件" + json_file + "转化完成");
            }
            else
            {
                ui->textBrowser->append("文件" + json_file + "转化异常返回" + QString::number(ret));
            }
            Sleep(200);
        }
    }

    ui->progressBar->setValue(60);
    QApplication::processEvents();

    if(ui->checkBox_excel->isChecked())
    {
        //第四步，对ptA、ptB文件进行算法分析，输出分析结果excel
        ui->textBrowser->append("第四步，对ptA、ptB文件进行算法分析，输出分析结果excel");
        getTpbFileInfo(current_dir);
        for (int i = 0; i < (int)m_TpbfilePaths.size();i++ )
        {
            QString tpb_file = m_TpbfilePaths.at(i);
            ui->textBrowser->append("分析文件" + tpb_file);
            ui->progressBar->setValue(60 + i*20.0/m_TpbfilePaths.size());
            QApplication::processEvents();

            QString strWorkPath = QCoreApplication::applicationDirPath();
            int ret = ptb_extern_xlsx( strWorkPath, tpb_file);
            if(ret == 0)
            {
                ui->textBrowser->append("文件" + tpb_file + "分析完成");
            }
            else
            {
                ui->textBrowser->append("文件" + tpb_file + "分析异常返回" + QString::number(ret));
            }
            Sleep(200);
        }
    }
    ui->progressBar->setValue(80);
    QApplication::processEvents();

    if(ui->checkBox_statistics->isChecked())
    {
        //第五步，对所有输出分析结果excel进行统计
        QString xlsx_statistics_file_name = "算法统计.xlsx";
        ui->textBrowser->append("第五步，对所有输出分析结果excel进行统计");
        ui->textBrowser->append("创建统计文件:"+folder_path+'/'+xlsx_statistics_file_name);
        QXlsx::Document write_xlsx;
        write_xlsx.addSheet("算法统计");
        //写表头
        //作业文件名 作业总量	推送伤损个数	推送比（个数/公里）
        //疑似	不到轻伤	轻伤	轻发	重伤	折断
        //非伤	核伤	鱼鳞伤	水平裂纹	接头伤损	铝热焊缝伤损	厂焊伤损	现场焊伤损
        //螺孔一象限裂纹	螺孔二象限裂纹	螺孔三象限裂纹	螺孔四象限裂纹	螺孔右侧水平裂纹	螺孔左侧水平裂纹
        //导孔一象限裂纹	导孔二象限裂纹	导孔三象限裂纹	导孔四象限裂纹	导孔右侧水平裂纹	导孔左侧水平裂纹
        //纵向水平裂纹	 斜裂纹	轨底横向裂纹	轨头异常	轨颚异常	轨腰异常	轨底异常	螺孔套孔	导孔套孔	多孔	人工标伤
        write_xlsx.write("A1","作业文件名");
        write_xlsx.write("B1","作业总量");
        write_xlsx.write("C1","推送伤损个数");
        write_xlsx.write("D1","推送比（个数/公里）");

        write_xlsx.write("E1","疑似");
        write_xlsx.write("F1","不到轻伤");
        write_xlsx.write("G1","轻伤");
        write_xlsx.write("H1","轻发");
        write_xlsx.write("I1","重伤");
        write_xlsx.write("J1","折断");

        write_xlsx.write("K1","非伤");
        write_xlsx.write("L1","核伤");
        write_xlsx.write("M1","鱼鳞伤");
        write_xlsx.write("N1","水平裂纹");
        write_xlsx.write("O1","接头伤损");
        write_xlsx.write("P1","铝热焊缝伤损");
        write_xlsx.write("Q1","厂焊伤损");
        write_xlsx.write("R1","现场焊伤损");
        write_xlsx.write("S1","螺孔一象限裂纹");
        write_xlsx.write("T1","螺孔二象限裂纹");
        write_xlsx.write("U1","螺孔三象限裂纹");
        write_xlsx.write("V1","螺孔四象限裂纹");
        write_xlsx.write("W1","螺孔右侧水平裂纹");
        write_xlsx.write("X1","螺孔左侧水平裂纹");
        write_xlsx.write("Y1","导孔一象限裂纹");
        write_xlsx.write("Z1","导孔二象限裂纹");
        write_xlsx.write("AA1","导孔三象限裂纹");
        write_xlsx.write("AB1","导孔四象限裂纹");
        write_xlsx.write("AC1","导孔右侧水平裂纹");
        write_xlsx.write("AD1","导孔左侧水平裂纹");
        write_xlsx.write("AE1","纵向水平裂纹");
        write_xlsx.write("AF1","斜裂纹");
        write_xlsx.write("AG1","轨底横向裂纹");
        write_xlsx.write("AH1","轨头异常");
        write_xlsx.write("AI1","轨颚异常");
        write_xlsx.write("AJ1","轨腰异常");
        write_xlsx.write("AK1","轨底异常");
        write_xlsx.write("AL1","螺孔套孔");
        write_xlsx.write("AM1","导孔套孔");
        write_xlsx.write("AN1","多孔");
        write_xlsx.write("AO1","人工标伤");

        getXlsxFileInfo(current_dir);
        for (int i = 0; i < (int)m_XlsxfilePaths.size();i++ )
        {
            QString xlsx_file = m_XlsxfilePaths.at(i);
            ui->textBrowser->append("统计中添加文件" + xlsx_file);
            ui->progressBar->setValue(80 + i*20.0/m_XlsxfilePaths.size());
            QApplication::processEvents();
            //读取xlsx文件内容
            //首先读取基础信息
            QXlsx::Document xlsx_read(xlsx_file);
            xlsx_read.selectSheet("基础信息");
            //作业文件名
            QString workFileName = xlsx_read.read("B1").toString();
            write_xlsx.write("A"+QString::number(i+2),workFileName);

            //作业总量
            QString workTotal = xlsx_read.read("B10").toString();
            write_xlsx.write("B"+QString::number(i+2),workTotal.toFloat());

            //读取伤损统计
            xlsx_read.selectSheet("伤损统计");
            //推送伤损个数
            int wound_number = xlsx_read.read("B1").toInt() + xlsx_read.read("B2").toInt()+xlsx_read.read("B3").toInt()
                    +xlsx_read.read("B4").toInt()+xlsx_read.read("B5").toInt()+xlsx_read.read("B6").toInt();
            write_xlsx.write("C"+QString::number(i+2),wound_number);
            //推送比（个数/公里）
            float total = workTotal.toFloat();
            float ratio = -9999.0;
            if(total == 0.0)
            {

            }
            else
            {
                ratio = wound_number/total;
            }
             write_xlsx.write("D"+QString::number(i+2),ratio);
             //"疑似"
             write_xlsx.write("E"+QString::number(i+2),xlsx_read.read("B1").toInt());
             //"不到轻伤"
             write_xlsx.write("F"+QString::number(i+2),xlsx_read.read("B2").toInt());
             //"轻伤"
             write_xlsx.write("G"+QString::number(i+2),xlsx_read.read("B3").toInt());
             //"轻发"
             write_xlsx.write("H"+QString::number(i+2),xlsx_read.read("B4").toInt());
             //"重伤"
             write_xlsx.write("I"+QString::number(i+2),xlsx_read.read("B5").toInt());
             //"折断"
             write_xlsx.write("J"+QString::number(i+2),xlsx_read.read("B6").toInt());

             //伤损类型
             write_xlsx.write("K"+QString::number(i+2),xlsx_read.read("B"+QString::number(9)).toInt());
             write_xlsx.write("L"+QString::number(i+2),xlsx_read.read("B"+QString::number(10)).toInt());
             write_xlsx.write("M"+QString::number(i+2),xlsx_read.read("B"+QString::number(11)).toInt());
             write_xlsx.write("N"+QString::number(i+2),xlsx_read.read("B"+QString::number(12)).toInt());
             write_xlsx.write("O"+QString::number(i+2),xlsx_read.read("B"+QString::number(13)).toInt());
             write_xlsx.write("P"+QString::number(i+2),xlsx_read.read("B"+QString::number(14)).toInt());
             write_xlsx.write("Q"+QString::number(i+2),xlsx_read.read("B"+QString::number(15)).toInt());
             write_xlsx.write("R"+QString::number(i+2),xlsx_read.read("B"+QString::number(16)).toInt());
             write_xlsx.write("S"+QString::number(i+2),xlsx_read.read("B"+QString::number(17)).toInt());
             write_xlsx.write("T"+QString::number(i+2),xlsx_read.read("B"+QString::number(18)).toInt());
             write_xlsx.write("U"+QString::number(i+2),xlsx_read.read("B"+QString::number(19)).toInt());
             write_xlsx.write("V"+QString::number(i+2),xlsx_read.read("B"+QString::number(20)).toInt());
             write_xlsx.write("W"+QString::number(i+2),xlsx_read.read("B"+QString::number(21)).toInt());
             write_xlsx.write("X"+QString::number(i+2),xlsx_read.read("B"+QString::number(22)).toInt());
             write_xlsx.write("Y"+QString::number(i+2),xlsx_read.read("B"+QString::number(23)).toInt());
             write_xlsx.write("Z"+QString::number(i+2),xlsx_read.read("B"+QString::number(24)).toInt());
             write_xlsx.write("AA"+QString::number(i+2),xlsx_read.read("B"+QString::number(25)).toInt());
             write_xlsx.write("AB"+QString::number(i+2),xlsx_read.read("B"+QString::number(26)).toInt());
             write_xlsx.write("AC"+QString::number(i+2),xlsx_read.read("B"+QString::number(27)).toInt());
             write_xlsx.write("AD"+QString::number(i+2),xlsx_read.read("B"+QString::number(28)).toInt());
             write_xlsx.write("AE"+QString::number(i+2),xlsx_read.read("B"+QString::number(29)).toInt());
             write_xlsx.write("AF"+QString::number(i+2),xlsx_read.read("B"+QString::number(30)).toInt());
             write_xlsx.write("AG"+QString::number(i+2),xlsx_read.read("B"+QString::number(31)).toInt());
             write_xlsx.write("AH"+QString::number(i+2),xlsx_read.read("B"+QString::number(32)).toInt());
             write_xlsx.write("AI"+QString::number(i+2),xlsx_read.read("B"+QString::number(33)).toInt());
             write_xlsx.write("AJ"+QString::number(i+2),xlsx_read.read("B"+QString::number(34)).toInt());
             write_xlsx.write("AK"+QString::number(i+2),xlsx_read.read("B"+QString::number(35)).toInt());
             write_xlsx.write("AL"+QString::number(i+2),xlsx_read.read("B"+QString::number(36)).toInt());
             write_xlsx.write("AM"+QString::number(i+2),xlsx_read.read("B"+QString::number(37)).toInt());
             write_xlsx.write("AN"+QString::number(i+2),xlsx_read.read("B"+QString::number(38)).toInt());
             write_xlsx.write("AO"+QString::number(i+2),xlsx_read.read("B"+QString::number(39)).toInt());
        }
        write_xlsx.saveAs(folder_path+'/'+xlsx_statistics_file_name);

    }
    ui->progressBar->setValue(100);
    QApplication::processEvents();

    QMessageBox::information(this,"","分析完成");
    ui->pushButton_ChooseDir->setEnabled(true);
    ui->pushButton_Process->setEnabled(false);
    ui->progressBar->setEnabled(false);
}






