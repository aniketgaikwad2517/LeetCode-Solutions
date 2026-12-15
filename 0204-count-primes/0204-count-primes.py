class Solution:
    def countPrimes(self, n: int) -> int:
        isPrime = [True] * n
        count = 0

        if n <= 2:
            return 0

        for i in range(2, n):
            if isPrime[i]:
                count += 1

            for j in range(i*2, n, i):
                isPrime[j] = False
        return count