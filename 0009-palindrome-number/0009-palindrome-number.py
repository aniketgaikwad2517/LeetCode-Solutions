class Solution:
    def isPalindrome(self, x: int) -> bool:
        string = str(x)
        if x >= 0 and x == int(string[::-1]):
            return True
        else:
            return False
