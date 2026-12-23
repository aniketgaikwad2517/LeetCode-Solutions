class Solution:
    def rotate(self, nums: list[int], k: int) -> None:
        a = k % len(nums) 
        nums[:] = nums[-a: ] + nums[:-a]
        