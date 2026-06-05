<!-- Generated from rule.html by extract-accessibility-rules.py -->

# 檢測碼與稽核評量碼編碼規則

為使本規範能適用於演變迅速之網頁科技，本規範之4原則、13指引及78成功準則，針對網頁科技之變動，評估現行檢測碼與稽核評量碼之適用性，將適時進行修改及調整作業，並針對新的網頁科技，添加新的檢測碼與稽核評量碼。

一、檢測碼格式

檢測碼之設計考慮包括網頁科技、檢測等級等因素。網站無障礙的設計流程中，應利用本文件提供之檢測碼，以電腦軟體檢測網頁是否符合特定檢測等級。

檢測碼格式為3碼文字與7碼數值，如：XX3141099C，此10碼字符共可分為5項如後說明。

1. 起始2碼文字代表為網頁科技的編碼簡稱，其可能值表列如後：

  編碼簡稱

  網頁科技

  AR

  ARIA (Accessible Rich Internet Applications suite of web standard)

  SC

  Client-side Scripting

  CS

  CSS (Cascading Style Sheet)

  FA

  Common Failure

  FL

  Flash

  GN

  General

  HM

  HTML (Hypertext Markup Language)

  ME

  Media

  PD

  PDF

  SV

  Server-side Scripting

  SL

  Silverlight

  SM

  SMIL (Synchronized Media Integration Language)

  TX

  Plain text
2. 第1位數碼代表為檢測等級，本數碼代表檢測碼所屬的檢測等級。
3. 第2、3、4、5位數碼代表為對應成功準則完整編碼，第2位數碼為檢測碼對應之原則；第3位數碼為檢測對應之指引；第4、5位數碼為檢測碼對應之成功準則自01開始編號。
4. 第6、7位數碼為對應成功準則內的流水號，本數碼為本檢測碼在對應成功準則內的流水編號。因為一個成功準則可能有超過10個檢測碼，因此採用 10 進位制的 2 位數，由 00 開始。其可能值為 00|01|02|03|……
5. 第3位文字碼用來指示為檢測碼類型，其值為C，代表可用軟體檢測之檢測碼。

二、稽核評量碼格式

稽核評量碼之設計考慮包括檢測等級、指引內容等因素。網站無障礙的設計流程中，應利用本文件提供之稽核評量碼，由網頁設計人員自行稽核及提供稽核人員稽核網站是否符合特定檢測等級。

稽核評量碼格式為3碼文字與7碼數值，如：XX3141099E，此10碼字符共可分為5項如後說明。

1. 起始2碼文字代表為網頁科技的編碼簡稱，其可能值表列如後：

  編碼簡稱

  網頁科技

  AR

  ARIA (Accessible Rich Internet Applications suite of web standard)

  SC

  Client-side Scripting

  CS

  CSS (Cascading Style Sheet)

  FA

  Common Failure

  FL

  Flash

  GN

  General

  HM

  HTML (Hypertext Markup Language)

  ME

  Media

  PD

  PDF

  SV

  Server-side Scripting

  SL

  Silverlight

  SM

  SMIL (Synchronized Media Integration Language)

  TX

  Plain text
2. 第1位數碼代表為檢測等級，本數碼代表稽核評量碼所屬的檢測等級。
3. 第2、3、4、5位數碼代表為對應成功準則完整編碼，第2位數碼為稽核評量碼對應之原則；第3位數碼為稽核評量碼對應之指引；第4、5位數碼為稽核評量碼對應之成功準則自01開始編號。
4. 第6、7位數碼為對應成功準則內的流水號，本數碼為稽核評量碼在對應成功準則內的流水編號。因為一個成功準則可能有超過10個稽核評量碼，因此採用10進位制的 2 位數，由 00 開始。其可能值為 00|01|02|03|……
5. 第3位文字碼用來指示為稽核評量碼類型，其值為E，代表可用人工檢測之稽核評量碼。
