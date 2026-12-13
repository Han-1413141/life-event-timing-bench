# 出生时刻和登记时刻怎样区分

法国档案卷有 305 人。其中出生地为巴黎、出生年份落在 1860 至 1924 年的 14 人，都找到了[巴黎市档案馆的民事登记影像](https://archives.paris.fr/archives-numerisees/etat-civil-de-paris/etat-civil-a-partir-de-1860/consulter-les-actes-detat-civil)。在原页上按登记区、姓名、出生日期、条目号和钟时核对。11 份写到小时，3 份写到半小时，按原文精度均与所用出生钟时相符。只写小时的文书不能据此认定实际出生在零分。

例如 ARCH11-0108 的文首给出下午四点一刻，后文才写到两天前晚上七点半出生。用前者排盘会把登记时间当成出生时间。下表把两者分开，按当地钟面记为 24 小时制。点击影像位置可查看馆方保存的原页。

| 题号 | 馆藏号及登记条目 | 影像位置 | 出生钟时 | 登记钟时 | 相隔天数 |
| --- | --- | --- | ---: | ---: | ---: |
| ARCH-0004 | V4E 3275，第 474 条 | [第 1/31 幅，右页下](https://archives.paris.fr/_recherche-images/show/372014/image/249137/0/full/full/0/default.jpg) | 6 时 | 15 时 | 1 |
| ARCH-0006 | V4E 3383，第 555 条 | [第 17/31 幅，左页第三条](https://archives.paris.fr/_recherche-images/show/372584/image/249707/16/full/full/0/default.jpg) | 20 时 30 分 | 14 时 | 2 |
| ARCH-0088 | V4E 2594，第 514 条 | [第 7/31 幅，左页上](https://archives.paris.fr/_recherche-images/show/368415/image/245538/6/full/full/0/default.jpg) | 11 时 | 12 时 | 2 |
| ARCH-0153 | V4E 10031，第 1231 条 | [第 31/31 幅，右侧单页中部](https://archives.paris.fr/_recherche-images/show/449515/image/326636/30/full/full/0/default.jpg) | 4 时 30 分 | 9 时 | 2 |
| ARCH-0155 | V4E 1834，第 1924 条 | [第 8/26 幅，左页上](https://archives.paris.fr/_recherche-images/show/364506/image/241629/7/full/full/0/default.jpg) | 5 时 | 11 时 30 分 | 1 |
| ARCH-0163 | V4E 10316，第 695 条 | [第 8/28 幅，左页中部](https://archives.paris.fr/_recherche-images/show/409000/image/286121/7/full/full/0/default.jpg) | 15 时 | 9 时 | 2 |
| ARCH-0261 | 20N 328，第 2385 条 | [第 4/22 幅，左页上](https://archives.paris.fr/_recherche-images/show/455151/image/332272/3/full/full/0/default.jpg) | 10 时 | 11 时 | 1 |
| ARCH-0298 | 3N 147，第 57 条 | [第 10/31 幅，右页下](https://archives.paris.fr/_recherche-images/show/433929/image/311050/9/full/full/0/default.jpg) | 14 时 | 12 时 | 3 |
| ARCH11-0032 | V4E 3496，第 1987 条 | [第 9/12 幅，左页上](https://archives.paris.fr/_recherche-images/show/373184/image/250307/8/full/full/0/default.jpg) | 16 时 | 11 时 | 3 |
| ARCH11-0035 | 7N 128_A，第 60 条 | [第 16/31 幅，右侧粘页上](https://archives.paris.fr/_recherche-images/show/434584/image/311705/15/full/full/0/default.jpg) | 23 时 | 17 时 | 3 |
| ARCH11-0042 | V4E 5972，第 832 条 | [第 11/31 幅，右页下](https://archives.paris.fr/_recherche-images/show/386527/image/263648/10/full/full/0/default.jpg) | 12 时 | 11 时 | 1 |
| ARCH11-0098 | V4E 6835，第 1904 条 | [第 24/31 幅，左页上](https://archives.paris.fr/_recherche-images/show/391315/image/268436/23/full/full/0/default.jpg) | 11 时 | 12 时 | 2 |
| ARCH11-0108 | 8N 154，第 1305 条 | [第 21/31 幅，右页上](https://archives.paris.fr/_recherche-images/show/434693/image/311814/20/full/full/0/default.jpg) | 19 时 30 分 | 16 时 15 分 | 2 |
| ARCH11-0227 | V4E 945，第 874 条 | [第 27/31 幅，左页上](https://archives.paris.fr/_recherche-images/show/359633/image/236756/26/full/full/0/default.jpg) | 15 时 | 13 时 | 3 |

[最先核对的 5 份](../data/clock/paris-5.json)和[后续 9 份、14 人总表](../data/clock/paris-14.json)列出馆藏号、影像位置、查阅日期、文件摘要和原文钟时。记录中的 `ARCH-0155` 已在上游档案关联出生证。其余 13 人在上游原始记录中为待核。上游等级按原版保留。305 人中尚有 291 人未在本项目核对出生登记原页。

这一组是按出生地、年代和馆藏确定的，含 11 道职业事件题和 3 道寿命题，共 12 种基础题面。不能用这 14 人推算全库出生记录的差错率。档案钟时、地方平太阳时和真太阳时的区别见[时辰对照卷](clock.md)。

## 影像与再利用

保存机构为 Archives de Paris，资料为 État civil de Paris, registres des naissances。影像及其他人员信息保留在档案馆。本项目给出独立核对的钟时与原页定位。参见馆方的[资料再利用说明](https://archives.paris.fr/archives-numerisees/reutilisation-des-informations-publiques)和[复制与传播说明](https://archives.paris.fr/informations-pratiques/reproduire-des-documents-darchives)。引用或转载原图时请核对相应条款。
