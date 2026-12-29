# Digital-Twin-Auto-Modeling
论文《实时事件日志驱动的采购流程数字孪生自动构建研究》相关代码

## 运行环境 
- **Python 3.10**
- **PIP 26.1.2**
- **Java 1.8**
  - Java 依赖保存在`external_tools` 中，可以通过[SplitMiner](https://apromore.com/research-lab/) (v1, 2, 3)下载
- **Arena 14**

## 1. submodel 文件夹
'模型'子目录下：Model_purchase.doe是原模型，Submodel_purchase.doe是经过改造后的具有数据记录功能的模型，承担物理层的数据收集作用，收集到的数据存储在'output'子目录下。
数据收集完毕后运行main.py,对Arena输出的txt：合并整理 → 转换时间 → 生成 Excel 事件日志 → 转成 XES → Split Miner 做流程发现，最终生成在'output'子目录下的Excel、 XES、BPMN三种格式文件。

## 2. bpmn_vbs文件夹
其中代码主要实现BPMN怎样融合参数并最终转换成vbs代码，运行生成ARENA模型。

运行main.py,在UI界面上传事件日志转化的BPMN文件和事件日志xlsx文件即可

main.py中引入了该目录下其他.py函数的功能，进行了集成，各单步以及最终生成的结果输出在'submodel\output子目录下

## 3. 修改延迟函数的模型 文件夹
对应论文 3.3 孪生模型自动生成与自适应的（3）孪生模型自适应 部分模型

## 4. external_tools文件夹
分割算法工具包

## 5. 其余文件
- **PurchasingExample.xlsx**: 事件日志原始数据

- **transXES.py**: 由于分割算法输入要求xes格式数据，本代码实现xlsx格式到xes格式的转换，输入PurchasingExample.xlsx，输出PurchasingExample.xes

- **splitminer.py**: 分割算法挖掘流程，输入PurchasingExample.xes，输出PurchasingExample_bpmn.bpmn


## 6.简要演示视频
通过网盘分享的文件：11月18日(1).mp4
链接: https://pan.baidu.com/s/12I7MOG4kRDUED2bQUjCUoQ?pwd=rxw6 提取码: rxw6
