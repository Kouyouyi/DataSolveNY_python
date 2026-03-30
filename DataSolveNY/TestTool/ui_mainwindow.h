/********************************************************************************
** Form generated from reading UI file 'mainwindow.ui'
**
** Created by: Qt User Interface Compiler version 5.14.2
**
** WARNING! All changes made in this file will be lost when recompiling UI file!
********************************************************************************/

#ifndef UI_MAINWINDOW_H
#define UI_MAINWINDOW_H

#include <QtCore/QVariant>
#include <QtWidgets/QApplication>
#include <QtWidgets/QCheckBox>
#include <QtWidgets/QFormLayout>
#include <QtWidgets/QHBoxLayout>
#include <QtWidgets/QLineEdit>
#include <QtWidgets/QMainWindow>
#include <QtWidgets/QMenuBar>
#include <QtWidgets/QProgressBar>
#include <QtWidgets/QPushButton>
#include <QtWidgets/QStatusBar>
#include <QtWidgets/QTextBrowser>
#include <QtWidgets/QVBoxLayout>
#include <QtWidgets/QWidget>

QT_BEGIN_NAMESPACE

class Ui_MainWindow
{
public:
    QWidget *centralwidget;
    QVBoxLayout *verticalLayout;
    QFormLayout *formLayout;
    QPushButton *pushButton_ChooseDir;
    QLineEdit *lineEdit_DirPath;
    QPushButton *pushButton_Process;
    QProgressBar *progressBar;
    QHBoxLayout *horizontalLayout;
    QCheckBox *checkBox_xcc;
    QCheckBox *checkBox_json;
    QCheckBox *checkBox_ptb;
    QCheckBox *checkBox_excel;
    QCheckBox *checkBox_statistics;
    QTextBrowser *textBrowser;
    QMenuBar *menubar;
    QStatusBar *statusbar;

    void setupUi(QMainWindow *MainWindow)
    {
        if (MainWindow->objectName().isEmpty())
            MainWindow->setObjectName(QString::fromUtf8("MainWindow"));
        MainWindow->resize(800, 600);
        centralwidget = new QWidget(MainWindow);
        centralwidget->setObjectName(QString::fromUtf8("centralwidget"));
        verticalLayout = new QVBoxLayout(centralwidget);
        verticalLayout->setObjectName(QString::fromUtf8("verticalLayout"));
        formLayout = new QFormLayout();
        formLayout->setObjectName(QString::fromUtf8("formLayout"));
        pushButton_ChooseDir = new QPushButton(centralwidget);
        pushButton_ChooseDir->setObjectName(QString::fromUtf8("pushButton_ChooseDir"));
        QSizePolicy sizePolicy(QSizePolicy::Minimum, QSizePolicy::Expanding);
        sizePolicy.setHorizontalStretch(0);
        sizePolicy.setVerticalStretch(0);
        sizePolicy.setHeightForWidth(pushButton_ChooseDir->sizePolicy().hasHeightForWidth());
        pushButton_ChooseDir->setSizePolicy(sizePolicy);

        formLayout->setWidget(0, QFormLayout::LabelRole, pushButton_ChooseDir);

        lineEdit_DirPath = new QLineEdit(centralwidget);
        lineEdit_DirPath->setObjectName(QString::fromUtf8("lineEdit_DirPath"));
        QSizePolicy sizePolicy1(QSizePolicy::Expanding, QSizePolicy::Expanding);
        sizePolicy1.setHorizontalStretch(0);
        sizePolicy1.setVerticalStretch(0);
        sizePolicy1.setHeightForWidth(lineEdit_DirPath->sizePolicy().hasHeightForWidth());
        lineEdit_DirPath->setSizePolicy(sizePolicy1);
        lineEdit_DirPath->setReadOnly(true);

        formLayout->setWidget(0, QFormLayout::FieldRole, lineEdit_DirPath);

        pushButton_Process = new QPushButton(centralwidget);
        pushButton_Process->setObjectName(QString::fromUtf8("pushButton_Process"));
        pushButton_Process->setEnabled(false);
        sizePolicy.setHeightForWidth(pushButton_Process->sizePolicy().hasHeightForWidth());
        pushButton_Process->setSizePolicy(sizePolicy);

        formLayout->setWidget(1, QFormLayout::LabelRole, pushButton_Process);

        progressBar = new QProgressBar(centralwidget);
        progressBar->setObjectName(QString::fromUtf8("progressBar"));
        progressBar->setEnabled(false);
        sizePolicy1.setHeightForWidth(progressBar->sizePolicy().hasHeightForWidth());
        progressBar->setSizePolicy(sizePolicy1);
        progressBar->setValue(0);
        progressBar->setTextVisible(false);
        progressBar->setInvertedAppearance(false);

        formLayout->setWidget(1, QFormLayout::FieldRole, progressBar);


        verticalLayout->addLayout(formLayout);

        horizontalLayout = new QHBoxLayout();
        horizontalLayout->setObjectName(QString::fromUtf8("horizontalLayout"));
        checkBox_xcc = new QCheckBox(centralwidget);
        checkBox_xcc->setObjectName(QString::fromUtf8("checkBox_xcc"));
        checkBox_xcc->setChecked(false);

        horizontalLayout->addWidget(checkBox_xcc);

        checkBox_json = new QCheckBox(centralwidget);
        checkBox_json->setObjectName(QString::fromUtf8("checkBox_json"));
        checkBox_json->setChecked(false);

        horizontalLayout->addWidget(checkBox_json);

        checkBox_ptb = new QCheckBox(centralwidget);
        checkBox_ptb->setObjectName(QString::fromUtf8("checkBox_ptb"));
        checkBox_ptb->setChecked(false);

        horizontalLayout->addWidget(checkBox_ptb);

        checkBox_excel = new QCheckBox(centralwidget);
        checkBox_excel->setObjectName(QString::fromUtf8("checkBox_excel"));
        checkBox_excel->setChecked(false);

        horizontalLayout->addWidget(checkBox_excel);

        checkBox_statistics = new QCheckBox(centralwidget);
        checkBox_statistics->setObjectName(QString::fromUtf8("checkBox_statistics"));

        horizontalLayout->addWidget(checkBox_statistics);


        verticalLayout->addLayout(horizontalLayout);

        textBrowser = new QTextBrowser(centralwidget);
        textBrowser->setObjectName(QString::fromUtf8("textBrowser"));

        verticalLayout->addWidget(textBrowser);

        verticalLayout->setStretch(0, 2);
        verticalLayout->setStretch(1, 1);
        verticalLayout->setStretch(2, 10);
        MainWindow->setCentralWidget(centralwidget);
        menubar = new QMenuBar(MainWindow);
        menubar->setObjectName(QString::fromUtf8("menubar"));
        menubar->setGeometry(QRect(0, 0, 800, 23));
        MainWindow->setMenuBar(menubar);
        statusbar = new QStatusBar(MainWindow);
        statusbar->setObjectName(QString::fromUtf8("statusbar"));
        MainWindow->setStatusBar(statusbar);

        retranslateUi(MainWindow);

        QMetaObject::connectSlotsByName(MainWindow);
    } // setupUi

    void retranslateUi(QMainWindow *MainWindow)
    {
        MainWindow->setWindowTitle(QCoreApplication::translate("MainWindow", "MainWindow", nullptr));
        pushButton_ChooseDir->setText(QCoreApplication::translate("MainWindow", "\351\200\211\346\213\251\346\226\207\344\273\266\345\244\271", nullptr));
        pushButton_Process->setText(QCoreApplication::translate("MainWindow", "\345\274\200\345\247\213\345\210\206\346\236\220", nullptr));
        checkBox_xcc->setText(QCoreApplication::translate("MainWindow", "\350\275\254gcb", nullptr));
        checkBox_json->setText(QCoreApplication::translate("MainWindow", "\350\275\254json", nullptr));
        checkBox_ptb->setText(QCoreApplication::translate("MainWindow", "\350\275\254ptb", nullptr));
        checkBox_excel->setText(QCoreApplication::translate("MainWindow", "\350\275\254excel", nullptr));
        checkBox_statistics->setText(QCoreApplication::translate("MainWindow", "excel\347\273\237\350\256\241", nullptr));
    } // retranslateUi

};

namespace Ui {
    class MainWindow: public Ui_MainWindow {};
} // namespace Ui

QT_END_NAMESPACE

#endif // UI_MAINWINDOW_H
