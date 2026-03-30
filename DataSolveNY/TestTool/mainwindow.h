#ifndef MAINWINDOW_H
#define MAINWINDOW_H

#include <QMainWindow>
#include <QDir>


QT_BEGIN_NAMESPACE
namespace Ui { class MainWindow; }
QT_END_NAMESPACE

class MainWindow : public QMainWindow
{
    Q_OBJECT

public:
    MainWindow(QWidget *parent = nullptr);
    ~MainWindow();

    void getGcbFileInfo(QDir& folder);
    void getXxcFileInfo(QDir& folder);
    void getJsonFileInfo(QDir& folder);
    void getTpbFileInfo(QDir& folder);
    void getXlsxFileInfo(QDir& folder);

private slots:
    void on_pushButton_ChooseDir_clicked();

    void on_pushButton_Process_clicked();

private:
    Ui::MainWindow *ui;

public:
    QString folder_path;
    std::vector<QString> m_GcbfilePaths;
    std::vector<QString> m_XxcfilePaths;
    std::vector<QString> m_JsonfilePaths;
    std::vector<QString> m_TpbfilePaths;
    std::vector<QString> m_XlsxfilePaths;
};
#endif // MAINWINDOW_H
