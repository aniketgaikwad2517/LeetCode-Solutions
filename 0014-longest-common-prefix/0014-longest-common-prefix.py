class Solution:
    def longestCommonPrefix(self, strs: list[str]) -> str:
        result = ""
        a = min(list(map(len, strs)))
        b = True
        for i in range(a):
            ch = strs[0][i]
            for j in range(1, len(strs)):
                if(ch != strs[j][i]):
                    b = False
                    break      
            else:
                result += ch
            if not b:
                break
        return result