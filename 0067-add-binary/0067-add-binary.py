class Solution:
    def addBinary(self, a: str, b: str) -> str:
        ans = ""
        if(len(a) < len(b)):
            a = "0" * (len(b) - len(a)) + a
        elif(len(a) > len(b)):
            b = "0" * (len(a) - len(b)) + b
        a = a[::-1]
        b = b[::-1]
        count = 0
        for i in range(len(a)):
            if(a[i]=="0" and b[i]=="0"):
                if count == 1:
                    ans = "1" + ans
                    count = 0
                else:
                    ans = "0" + ans

            elif((a[i]=="0" and b[i]=="1") or (a[i]=="1" and b[i]=="0")):
                if count == 1:
                    ans = "0" + ans
                    count = 1
                else:
                    ans = "1" + ans
            elif(a[i]=="1" and b[i]=="1"):
                if count == 1:
                    ans = "1" + ans
                    count = 1
                else:
                    ans = "0" + ans
                    count = 1
        if count == 1:
            ans = "1" + ans
        
        return ans
             
        