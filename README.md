# 摩尔斯电码能不能用完全相同的信号能够传达相反意思？

假如你把下个月的房租藏在旧鞋盒里，搬家时朋友举着它问“这也扔吗？”你赶紧回了封电报。他把 32 声点划一声不差地记了下来，转身就把鞋盒扔上了垃圾车。

你发的是第一句，他读成了第二句。

**CASH NOT TRASH**　这是现金，别当成垃圾。  
**TRASH NOT CASH**　这是垃圾，别当成现金。

**32 声点划一声不改，连单词之间的分界都一样。** 两封电报各长 115 拍，按每拍 80 毫秒算，都是 9.2 秒。

把第 1 声后的停顿从 1 拍拉长到 3 拍，再把第 20 声后的停顿从 3 拍缩短到 1 拍。前一个 C 拆成了 T 和 R，后面的 T 和 R 合成了 C。现金和垃圾就这样换了位置。

[下载 ZIP](https://github.com/fengzian0116/morse-code/archive/refs/heads/main.zip) · [AI 复现提示词](PROMPT.md)

![同一串点划，两种停顿。](preview.png)

解压后双击 [index.html](index.html)，离线就能玩。先点 **「前 4 声　A → B」**。只听第一声长划之后空了多久。

```text
 A    C      A   S    H        N   O    T       T  R     A   S    H
      -.-.   .-  ...  ....  /  -.  ---  -    /  -  .-.   .-  ...  ....
 B    T  R   A   S    H        N   O    T       C        A   S    H
      - .-.  .-  ...  ....  /  -.  ---  -    /  -.-.     .-  ...  ....
```

`-.-.` 一口气发完读作 C。第一划之后多停两拍，就成了 T 和 R。趁车还没开，你还有时间补发一个词。点「抢回鞋盒」，再点第 1 处黄色长线。TRASH 就会变回 CASH。也可以输入自己的英文单词，查谁跟它用同一串点划。

## 还有三对电报

| 读法 A | 读法 B | 点划数 | A / B 拍数 |
| --- | --- | ---: | ---: |
| NINA BEAT DENA | DENA BEAT NINA | 24 | 95 / 95 |
| IS HE SAFE | HE IS SAFE | 20 | 65 / 65 |
| FIRE THE STAFF | FEEL THE SCREEN | 30 | 103 / 105 |

- 妮娜和迪娜，谁赢了谁？一长三短，第 2 声后分开是 NI，第 3 声后分开是 DE。
- “他安全吗？”和“他很安全。”开头都是两组五连点。把每组分成 2 加 3 或 4 加 1，就能在 IS 和 HE 之间切换。问号只出现在译文里。
- “解雇员工”和“摸一摸屏幕”也共用一串点划。这一次，后者多一个字母，所以多了两拍。

四组都是按规则编写的例句。每一处改动都能在[逐封电报记录](results/telegrams.json)里找到。

## 整本词典里有多少这样的词

把 [ENABLE1](https://github.com/dolph/dictionary/blob/233d25a56b9ac8bef906916ccf091a976995cce0/enable1.txt) 中的 172,823 个词转换为摩尔斯电码，只保留点和划，得到 157,363 串不同信号。其中 **10,330 串能读成多个词**，一共涉及 25,790 个词。即使知道整段持续了多久，仍有 12,522 个词分不开。

按无序词对统计，24,672 对同码词中，有 3,268 对只差一处停顿的长短。有 8,803 对总时长相同，其中 3,825 对只要把一个字母分界挪到另一个位置。[核对汇总数字](results/summary.json)

有没有两个现成的反义词恰好同码？逐对检查 [Princeton WordNet 3.0](https://wordnet.princeton.edu/documentation/wndb5wn) 中拼写不同、只含英文字母的 3,237 对直接反义词，结果是 0。开头的办法是让两个同码词分别站在 NOT 两边，再交换位置。

## 13 个词，竟比 9 个更好猜

网页里的听辨挑战先给你一串点划和所有候选词。每次选一处间隙，听它前后的两声，判断中间停了 1 拍还是 3 拍。点「建议下一处」可以请程序帮你选位置。

| 候选之一 | 候选数 | 必须预先选好位置 | 每次听完再选 | 建议先听第几声之后 |
| --- | ---: | ---: | ---: | ---: |
| CASH | 8 | 5 次 | 3 次 | 6 |
| BATH | 13 | 7 次 | 4 次 | 3 |
| MINUS | 9 | 5 次 | 5 次 | 2 |

表里给的是保证能认出任何一个候选词所需的最少次数。13 个词那组听第 3 处，候选就分成 6 个和 7 个。两边各再听至多 3 处就能认出答案。

9 个词那组，假设谜底是 **GRITS**。它和 MERITS 只在第 2 处不同，和 GREETS 只在第 7 处不同。要排除 GASTS、GENUS、GRIDE 还得分别听第 5 或 6 处、第 4 或 8 处、第 9 或 11 处。五组位置互不重叠，听完 4 处还会剩下一个冒牌货。

[完整词组表](results/groups.csv)按点划串列出所有候选、最少次数、建议首问和一组最短的固定位置。10,330 组里，能边听边选时有 7,368 组只需听 1 次，只有 2 组最坏需要 5 次。

## 复算

Python 3.10 或更新版本，标准库即可。在仓库内运行下面的命令。默认断网核验，只读已有文件。

```sh
python verify.py
```

[程序](morse.py)逐个尝试所有能区分候选的间隙，分别计算短停顿和长停顿之后还要听几次。两者取较大值，再选最省次数的间隙。同分时优先选择两边候选数更接近的间隙，再选编号较小的。固定位置的玩法则按数量从少到多枚举，只要每个候选在这些位置的停顿组合都不同，就可以停下。

网页用 JavaScript 独立计算听辨策略。Python 核验会重算全部词组和电报，检查词表指纹、收发时长、分词位置，并用直接搜索和逐个谜底试玩核对策略。

| 命令 | 用途 |
| --- | --- |
| `python -B vocabulary.py --download` | 联网读取固定版本的 ENABLE1，对照本地词表 |
| `python -B vocabulary.py --file enable1.txt --write` | 从原始文本重新生成网页词表 |
| `python -B study.py --write` | 重建码表与全部结果 |
| `python -B antonyms.py --download` | 单独下载 WordNet 压缩包到内存，复算直接反义词 |
| `python -B antonyms.py --file wordnet.zip` | 已有压缩包时离线检查反义词 |

## 码表、词库与前人的玩法

[ITU-R M.1677-1](https://www.itu.int/rec/R-REC-M.1677-1-200910-I/) 附件 1 第一部分给出 A 到 Z 的码表和信号时长。点响 1 拍，划响 3 拍。字母内停 1 拍，字母间停 3 拍，单词间停 7 拍。从第一声开始算到最后一声结束。抹去分界时，所有静音都缩为 1 拍，保留每一声的轮廓。网页用 Web Audio 合成 650 Hz 正弦音，默认电报每拍 80 毫秒，编辑和听辨片段分别放慢到每拍 125 和 155 毫秒。

[词表](data/enable.js)由 M. Cooper 与 Alan Beale 编制，作者已将 ENABLE 放入[公有领域](https://github.com/en-wl/wordlist/blob/b22230cc5250887737fdefe9ca4c9d9d01230eaa/scowl/Copyright#L151-L173)。网页在原始文本外加了一层 JavaScript 字符串。人名例子从[美国新生儿姓名资料](https://github.com/hadley/data-baby-names)中选取。另行检查反义词用到 [NLTK 保存的 WordNet 压缩包](https://github.com/nltk/nltk_data/blob/gh-pages/packages/corpora/wordnet.zip)和 [Princeton 的直接反义关系定义](https://wordnet.princeton.edu/documentation/wninput5wn)，去掉词性位置标记，合并大小写和反向重复记录。

文字游戏里早有 [Isomorse](https://rec-puzzles.org/wordplay/) 这种同码词。[DataGenetics](https://www.datagenetics.com/blog/march42012/) 列过歧义词组，[Smooshed Morse Code](https://www.reddit.com/r/dailyprogrammer/comments/cmd1hb/20190805_challenge_380_easy_smooshed_morse_code_1/) 也用 ENABLE 出过谜题。这里继续问，怎样让一句话反过来说，又怎样只凭几处安静把它听清楚。
