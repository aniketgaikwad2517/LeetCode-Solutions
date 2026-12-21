class Solution:
    def maxProfit(self, prices: list[int]) -> int:
        minimum = prices[0]
        maximum = 0
        for i in prices:
            if i < minimum:
                minimum = i
            if i - minimum > maximum:
                maximum = i - minimum


        return maximum