// DataSolveTest_Console.cpp : 此文件包含 "main" 函数。程序执行将在此处开始并结束。
//

#include "DataSolveLib.h"
#include <windows.h>



int _tmain(int argc, TCHAR* argv[])
{
	uint8_t ret = 0;
	char pFilePath[5000] = { 0 };
	FILE *pf = nullptr;
	errno_t err = fopen_s(&pf, "./Log.txt", "r");
	fread(pFilePath, 1, 5000, pf);
	printf("%s\n", pFilePath);

	AlgInit(pFilePath, (int)strlen(pFilePath)); 



	File4Nodejs node;
	ret = SetFile(pFilePath, (int)strlen(pFilePath), &node);
	printf("SetFile Result: %d\n", ret);


	int channelOffset[CH_N] = { 0 };
	SetChannelOffset(channelOffset, CH_N);


	ret = BeginAnalyse(0, nullptr, 0);
	printf("BeginAnalyse Result: %d\n", ret);

	uint32_t useL = 0, woundCount = 0, currentBlock = 0;
	uint8_t isFinish = 0;
	while (isFinish == 0)
	{
		GetAnalyseProcess(&useL, &currentBlock, &woundCount, &isFinish);
		Sleep(1);
	}
	printf("Analyse %s\n", "Finish");


	double walk1, walk2;
	GetWalk(&walk1, &walk2);
	printf("walk1 = %lf\n", walk1);
	printf("walk2 = %lf\n", walk2);


	FileSolveInfo fileSolveInfo;
	GetSolveInfoItemCount(&fileSolveInfo);

	printf("WoundCount：%d\n", fileSolveInfo.WoundCount);
	printf("pmCount：%d\n", fileSolveInfo.MarkCount);
	printf("BlockCount：%d\n", fileSolveInfo.BlockCount);
	printf("BacCount：%d\n", fileSolveInfo.BackCount);

	fileSolveInfo.Backs = new	BackAction[fileSolveInfo.BackCount];
	fileSolveInfo.Blocks = new	BLOCK_B4Nodejs[fileSolveInfo.BlockCount];
	fileSolveInfo.Marks = new	Position_Mark_RAW[fileSolveInfo.MarkCount];
	fileSolveInfo.Wounds = new	Wound4Nodejs[fileSolveInfo.WoundCount];
	fileSolveInfo.QualityInfo.ErroeRects = new	ErroeRect[fileSolveInfo.QualityInfo.ErroeRectCount];
	fileSolveInfo.QualityInfo.LoseCouples = new	LoseCouple[fileSolveInfo.QualityInfo.LoseCoupleCount];
	fileSolveInfo.QualityInfo.ManualMarKs = new	Position_Mark_RAW[fileSolveInfo.QualityInfo.ManualMarkCount];
	fileSolveInfo.QualityInfo.LoseDetects = new	LoseDetect[fileSolveInfo.QualityInfo.LoseDetectCount];
	GetSolveInfo(&fileSolveInfo);




	int blockIndex = 0;
	uint32_t fCount = 0, ret2 = 0;
	A_Frame4Nodejs *pFrames = new A_Frame4Nodejs[200000];
	ret2 = SolveTPA(node.NewFileName, fileSolveInfo.Blocks[blockIndex].AStartPos, fileSolveInfo.Blocks[blockIndex].Index, fileSolveInfo.Blocks[blockIndex].IndexL2, node.sizeA, pFrames, &fCount);
	for (int i = 0; i < fCount; ++i)
	{
		printf("Step = %d, Horizon = %d\n", pFrames[i].Step, pFrames[i].Horizon);
	}
	delete pFrames;

	B_Step4Nodejs* step = new B_Step4Nodejs[1000];
	B_Row4Nodejs* row = new B_Row4Nodejs[66000];
	uint32_t stepCount, rowCount;
	BLOCK blockHead;
	printf("*******************%d\n", 2);
	ret2 = SolveTPB(node.NewFileName, fileSolveInfo.Blocks[blockIndex].BStartPos, blockIndex, fileSolveInfo.Blocks[blockIndex].IndexL2, node.sizeB, &blockHead, step, &stepCount, row, &rowCount);
	printf("StepCount = %d, rowCount = %d\n", stepCount, rowCount);

	for (int i = 0; i < rowCount; ++i)
	{
		printf("Step = %d, Row = %d, Draw = %d\n", row[i].Step, row[i].Row, row[i].Point.Draw1);
	}

	delete step; step = nullptr;
	delete row; row = nullptr;

	delete fileSolveInfo.Backs; fileSolveInfo.Backs = nullptr;
	delete fileSolveInfo.Blocks; fileSolveInfo.Blocks = nullptr;
	delete fileSolveInfo.Marks; fileSolveInfo.Marks = nullptr;
	delete fileSolveInfo.Wounds; fileSolveInfo.Wounds = nullptr;
	delete fileSolveInfo.Backs;
	delete fileSolveInfo.Backs;
	delete fileSolveInfo.Backs;
	delete fileSolveInfo.Backs;

	return 0;

}