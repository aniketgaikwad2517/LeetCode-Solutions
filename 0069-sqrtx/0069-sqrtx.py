class Solution:
    def mySqrt(self, x: int) -> int:
        result = 0
        i = 1
        while(i*i <= x):
            if(i*i == x):
                result = i
                return i
            else:
                result += 1
            i += 1
        return result