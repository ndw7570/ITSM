package badfixture.frame.core;

import badfixture.frame.config.Wiring;
import badfixture.frame.shop.web.ShopController;
import badfixture.frame.users.entity.Secret;

public class LeakyCore {

    public Object[] reach() {
        return new Object[] {new Wiring(), new Secret(), ShopController.class};
    }
}
