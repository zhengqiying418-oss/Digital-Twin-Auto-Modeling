import generateLog
import transxml
import splitminer

# Arena 输出 txt → 合并整理 → 转换时间 → 生成 Excel 事件日志 → 转成 XES → Split Miner 做流程发现。
def main():
    generateLog.genaratelog()
    transxml.transxml()
    splitminer.miner()

if __name__ == "__main__":
    main()
