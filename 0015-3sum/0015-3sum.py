class Solution:
    def threeSum(self, nums: list[int]) -> list[list[int]]:
        result_list = []
        length = len(nums)

        nums.sort()

        for i in range(length - 2):

            # Skip duplicate first elements
            if i > 0 and nums[i] == nums[i - 1]:
                continue

            left = i + 1
            right = length - 1

            while left < right:

                total = nums[i] + nums[left] + nums[right]

                if total == 0:
                    result_list.append(
                        [nums[i], nums[left], nums[right]]
                    )

                    left += 1
                    right -= 1

                    # Skip duplicate left values
                    while left < right and nums[left] == nums[left - 1]:
                        left += 1

                    # Skip duplicate right values
                    while left < right and nums[right] == nums[right + 1]:
                        right -= 1

                elif total < 0:
                    left += 1

                else:
                    right -= 1

        return result_list