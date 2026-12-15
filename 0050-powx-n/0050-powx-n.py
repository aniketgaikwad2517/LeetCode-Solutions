class Solution:
    def myPow(self, x: float, n: int) -> float:
        num = x ** n

        return round(num, 5)