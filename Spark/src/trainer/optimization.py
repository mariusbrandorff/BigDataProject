'''
FUNCTION fitParameters(observedVariances):

    FUNCTION loss(omega, alpha, beta):

        previousVariance = average(observedVariances)
        totalLoss = 0

        FOR t = 1 TO length(observedVariances) - 1:

            prediction = predictVariance(
                omega,
                alpha,
                beta,
                observedVariances[t - 1],
                previousVariance
            )

            actual = observedVariances[t]

            totalLoss += log(prediction) + actual / prediction

            previousVariance = prediction

        RETURN totalLoss

    parameters = minimize(
        loss,
        constraints = {
            omega > 0,
            alpha >= 0,
            beta >= 0,
            alpha + beta < 1
        }
    )

    RETURN parameters
'''



def fitParameters(observedVariances):
    pass
    